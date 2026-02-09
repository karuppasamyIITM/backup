import logging
import sys
import yaml
import os
import pandas as pd
from google.cloud import bigquery
import re
from datetime import datetime

start_time = datetime.now()
# Set up logging
log_file = "execution_log.log"
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s", handlers=[
    logging.FileHandler(log_file),
    logging.StreamHandler(sys.stdout)
])

# INPUT START 
term_code = "F1-2026"
programs = ["DS"]
queryfile = yaml.safe_load(open('C:/ksams/AllConfig/Query/query.yaml'))

# INPUT END

#SUB FUNCTION START
# Function to initialize BigQuery Client
def init_bigquery_client(program):
    key_path = f'C:/ksams/AllConfig/Bigquery/{program}_BIGQUERY.json'
    if not os.path.exists(key_path):
        sys.exit(1)
    return bigquery.Client.from_service_account_json(key_path)


# Function to query BigQuery
def query_bigquery(client, query):
    try:
        print(query)
        query_job = client.query(query)  # Execute query
        results = query_job.result()  # Fetch results
        # Convert to DataFrame only if results are not empty
        data = pd.DataFrame([dict(row) for row in results]) if results.total_rows > 0 else pd.DataFrame()
        return data
    except Exception as e:
        print(query)  # Replace with logging if needed
        return pd.DataFrame()  # Return empty DataFrame in case of failure
    
    
def project_receipt_calculation(queryfile,program,db,term_code,client):
    query = str(
        queryfile["EXPENSE_MANAGER"]["TCRA_COURSE_PROJECT"]
    ).format(
        term_code=term_code,
        db=db
    )

    logging.debug("Executing BigQuery for course applicability.")
    sc_sp_results = query_bigquery(client, query)
    return sc_sp_results


def process_fee_breakdown(df, program):
    """
    Process fee breakdown per student and program based on type (NEW_COURSE, NEW)
    Priority for course fees: CSR -> Wallet -> RP
    Priority for other fees: Wallet -> RP (CSR not used)
    """
    # Get unique values per student and program
    unique_cols = ['course_fee', 'exam_fee', 'kept_alive_fee', 'rka_fine', 
                   'credit_transfer_fee', 'alumni_fee', 'student_activity_fee',
                   'total_fee', 'student_wallet_used', 'applicable_scholarship_amount', 'final_fee']
    
    # Create a list to store processed rows
    processed_rows = []
    other_fee_rows = []
    
    # Group by student email and program (though program is already filtered in main)
    for (email, prog), student_data in df.groupby(['email', df['program'] if 'program' in df.columns else pd.Series([program]*len(df), index=df.index)]):
        # Get unique fee values (should be same for all rows of a student in same program)
        student_fees = student_data.iloc[0][unique_cols].to_dict()
        
        # Total amounts available
        total_csr = student_fees['applicable_scholarship_amount']
        total_wallet = student_fees['student_wallet_used']
        total_rp = student_fees['final_fee']
        
        # Remaining amounts to allocate
        remaining_csr = total_csr
        remaining_wallet = total_wallet
        remaining_rp = total_rp
        
        # Process each course for the student
        for idx, row in student_data.iterrows():
            original_course_fee = row.get('course_wise_fee', 0)
            fee_waiver_percent = row.get('fee_waiver', 0)
            course_type = row.get('type', '')
            
            # Fee waiver not applicable for repeat types
            if course_type in ['REPEAT_OPPE_ONLY', 'REPEAT_END_TERM_ONLY', 'REPEAT_OPPE_AND_END_TERM_ONLY']:
                fee_waiver_percent = 0
            
            # Calculate actual course fee after fee waiver percentage
            fee_waiver_amount = original_course_fee * (fee_waiver_percent / 100)
            course_fee = original_course_fee - fee_waiver_amount
            
            # Allocate payment for this course
            csr_used = min(course_fee, max(0, remaining_csr))
            remaining_csr -= csr_used
            course_fee -= csr_used
            
            wallet_used = min(course_fee, max(0, remaining_wallet))
            remaining_wallet -= wallet_used
            course_fee -= wallet_used
            
            rp_used = min(course_fee, max(0, remaining_rp))
            remaining_rp -= rp_used
            
            # Create processed row
            processed_row = {
                'program': program,
                'email': row['email'],
                'course_name': row['course_name'],
                'course_code': row['course_code'],
                'type': row['type'],
                'fee_waiver_percent': fee_waiver_percent,
                'course_wise_fee': original_course_fee,
                'fee_waiver_amount': fee_waiver_amount,
                'actual_course_fee': original_course_fee - fee_waiver_amount,
                'CSR': csr_used,
                'Wallet': wallet_used,
                'RP': rp_used
            }
            processed_rows.append(processed_row)
        
        # Process other fees (exam, kept_alive, rka_fine, credit_transfer, alumni, student_activity)
        # These fees use only Wallet and RP (not CSR)
        other_fees = {
            'exam_fee': student_fees['exam_fee'],
            'kept_alive_fee': student_fees['kept_alive_fee'],
            'rka_fine': student_fees['rka_fine'],
            'credit_transfer_fee': student_fees['credit_transfer_fee'],
            'alumni_fee': student_fees['alumni_fee'],
            'student_activity_fee': student_fees['student_activity_fee']
        }
        
        for fee_name, fee_amount in other_fees.items():
            fee_amount = fee_amount or 0
            if fee_amount > 0:
                # Allocate from wallet first, then RP
                wallet_used_other = min(fee_amount, max(0, remaining_wallet))
                remaining_wallet -= wallet_used_other
                fee_amount -= wallet_used_other
                
                rp_used_other = min(fee_amount, max(0, remaining_rp))
                remaining_rp -= rp_used_other
                
                other_fee_row = {
                    'program': program,
                    'email': email,
                    'course_name': fee_name.replace('_', ' ').title(),
                    'course_code': fee_name.upper(),
                    'type': 'OTHER_FEE',
                    'fee_waiver_percent': 0,
                    'course_wise_fee': other_fees[fee_name],
                    'fee_waiver_amount': 0,
                    'actual_course_fee': other_fees[fee_name],
                    'CSR': 0,
                    'Wallet': wallet_used_other,
                    'RP': rp_used_other
                }
                other_fee_rows.append(other_fee_row)
    
    # Combine course rows and other fee rows
    all_rows = processed_rows + other_fee_rows
    return pd.DataFrame(all_rows)
    

def generate_summary_table(df, term_code):
    """
    Generates a summary table:
    Course | Course Type | Fee Waiver | IITM Amount | Course Fee | No of Students | Amount | Date | Term | Level | Payment Via
    """

    # Standard fields
    df["Date"] = datetime.now().strftime("%d-%m-%Y")
    df["Term"] = term_code
    df["Level"] = "FOUNDATION"   # If dynamic needed, you can map later

    # IITM Amount = actual_course_fee
    df["Iitm_Amount"] = df["actual_course_fee"]

    # Payment Via priority (same logic you requested: RP if RP>0, else Wallet, else CSR)
    def payment_via(row):
        if row["RP"] > 0:
            return "RP"
        if row["Wallet"] > 0:
            return "Wallet"
        if row["CSR"] > 0:
            return "CSR"
        return "N/A"

    df["Payment_Via"] = df.apply(payment_via, axis=1)

    # Summary aggregation
    summary = df.groupby(
        ["course_name", "type", "fee_waiver_percent", "Iitm_Amount", "actual_course_fee",
         "Date", "Term", "Level", "Payment_Via"]
    ).agg(
        No_of_Students=("email", "nunique"),
        Amount=("Iitm_Amount", "sum")
    ).reset_index()

    # Rename columns to match your expected output
    summary.rename(columns={
        "course_name": "Course",
        "type": "Course Type",
        "fee_waiver_percent": "Fee Waiver",
        "Iitm_Amount": "Iitm Amount",
        "actual_course_fee": "Course Fee"
    }, inplace=True)

    return summary



    
#MAIN FUNCTION
def main(term_code, dad_qualifier_term_code=None):
    final_results = []

    for program in programs:
        print(program)

        client = init_bigquery_client(program)
        db = "PRODUCTION_DS_WAREHOUSE" if program == "DS" else "PRODUCTION_DATABASE"
        template = os.path.join("Input", f"{program}_QUALIFIER_FEE_RECEIPT.pdf")

        merged = project_receipt_calculation(queryfile, program, db, term_code, client)
        print(f"\n{program} - Columns: {list(merged.columns)}")
        print(f"{program} - Shape: {merged.shape}")

        if not merged.empty:
            os.makedirs("Output", exist_ok=True)
            input_file = f"Output/{program}_input_data_{term_code}.csv"
            merged.to_csv(input_file, index=False)
            logging.info(f"Exported {program} input data to {input_file}")

            processed_data = process_fee_breakdown(merged, program)
            final_results.append(processed_data)

            # ✔ Export processed receipt breakdown
            output_file = f"Output/{program}_project_receipt_{term_code}.csv"
            processed_data.to_csv(output_file, index=False)
            logging.info(f"Exported {program} processed data to {output_file}")

            # ✔ NEW MODULE: Generate summary table (your expected format)
            summary_table = generate_summary_table(processed_data, term_code)
            summary_file = f"Output/{program}_summary_{term_code}.csv"
            summary_table.to_csv(summary_file, index=False)
            logging.info(f"Exported summary table for {program} to {summary_file}")

        else:
            final_results.append(merged)

        logging.info(f"Executing modules for {program}")

    # Final combined export
    if final_results:
        combined_df = pd.concat(final_results, ignore_index=True)
        combined_output = f"C:\\ksams\\API\\Automation\\Foundation_process\\ALL_programs_project_receipt_{term_code}.csv"
        combined_df.to_csv(combined_output, index=False)
        logging.info(f"Exported combined data to {combined_output}")

    return final_results


if __name__ == "__main__":
    main(term_code)
        
        
        