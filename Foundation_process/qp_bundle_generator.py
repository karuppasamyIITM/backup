import pandas as pd
import numpy as np

class QPBundleGenerator:
    def __init__(self):
        self.MAX_COURSES_PER_BUNDLE = 15
        
    def process_data(self, df):
        """
        Process the input dataframe and assign QP bundles
        Args:
            df: Pandas DataFrame with email and course_code columns
        Returns:
            DataFrame with bundle assignments
        """
        # Clean column names by stripping whitespace
        df.columns = df.columns.str.strip()
        
        # Print column names for debugging
        print("Available columns:", df.columns.tolist())
        
        # Count courses per student
        student_course_count = df.groupby('email').size().reset_index(name='course_count')
        
        # Assign bundles based on course count
        def assign_bundle(count):
            if count <= 2:
                return 2
            elif count <= 3:
                return 3
            elif count <= 4:
                return 4
            else:
                return None
                
        student_course_count['qp_bundle'] = student_course_count['course_count'].apply(assign_bundle)
        
        # Merge bundle assignments back to original data
        result = df.merge(student_course_count[['email', 'qp_bundle']], on='email', how='left')
        return result

def main():
    # Read the CSV file with explicit encoding
    try:
        data = pd.read_csv('input.csv', encoding='utf-8')
        print("Data shape:", data.shape)
        
        # Initialize bundle generator
        generator = QPBundleGenerator()
        
        # Process data
        result = generator.process_data(data)
        
        # Generate summary report
        print("\nQP Bundle Summary:")
        print("-----------------")
        bundle_summary = result.groupby('qp_bundle').agg({
            'email': 'nunique',
            'course_code': 'count'
        }).rename(columns={
            'email': 'Number of Students',
            'course_code': 'Total Courses'
        })
        print(bundle_summary)
        
        # Save results
        result.to_csv('qp_bundles.csv', index=False)
        print("\nResults saved to qp_bundles.csv")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        print("\nPlease check if:")
        print("1. The input file exists")
        print("2. Column names are correct (should be 'email' and 'course_code')")
        print("3. The file is not open in another program")

if __name__ == "__main__":
    main()