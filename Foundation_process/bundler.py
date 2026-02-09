import argparse
import pprint
import csv

def create_student_courses_dict(csv_path):
    """
    Create a dictionary from a CSV file where:
    - Keys are student emails
    - Values are sets of course names the student is taking
    
    Parameters:
    - csv_path (str): Path to the CSV file
    
    Returns:
    - dict: Dictionary with emails as keys and sets of courses as values
    """
    # Initialize the result dictionary
    student_courses = {}
    
    # Read the CSV file
    with open(csv_path, 'r') as file:
        csv_reader = csv.reader(file)
        
        # Read the header row to get course names
        header = next(csv_reader)
        # Skip first column (likely an index), get student_email column, then skip the second column mentioned in original
        # The remaining columns should be course names
        course_names = header[3:]  # Skip first column, student_email column, and column at index 2
        
        # Process each row (student)
        for row in csv_reader:
            # Extract email from the row (column index 1 based on the original)
            email = row[1]
            
            # Get course names where value is 1, starting from index 3
            courses = set()
            for i, value in enumerate(row[3:]):
                if value == '1':
                    courses.add(course_names[i])
            
            # Add to dictionary
            student_courses[email] = courses
    
    return student_courses

def count_course_enrollments(student_courses_dict):
    """
    Create a dictionary with courses as keys and the number of enrolled students as values.
    
    Parameters:
    - student_courses_dict (dict): Dictionary with student emails as keys and sets of courses as values
    
    Returns:
    - dict: Dictionary with courses as keys and enrollment counts as values
    """
    # Initialize an empty dictionary for course counts
    course_counts = {}
    
    # Iterate through each student's course set
    for email, courses in student_courses_dict.items():
        for course in courses:
            # Increment the count for this course
            if course in course_counts:
                course_counts[course] += 1
            else:
                course_counts[course] = 1
    
    return course_counts

def get_related_courses(student_courses, current_bundle):
    """Given a map where each student is mapped to a set of courses, and a current bundle of courses:
    - find students who have at least one course in the bundle
    - find all courses taken by these students
    - return the union of these courses
    """
    related_courses = set()
    # pprint.pp(current_bundle)
    for s, c in student_courses.items():
        if len(c & current_bundle) > 0:
            # pprint.pp(c)
            # pprint.pp(c & current_bundle)
            related_courses |= c
            # print(f"Added {s}: {c}, {related_courses}")
    related_courses -= current_bundle
    return related_courses

def get_course_costs(student_courses, current_bundle, related_courses):
    """Given a map where each student is mapped to a set of courses, and a current bundle of courses:
    - get all courses remaining to be bundled (union of courses of each student)
    - calculate the cost:
      - total_cover: how many additional students would be completely covered by adding this course
      - partial_cover: how many students would be at least partially covered
    """
    # remaining_courses = set()
    # for s, c in student_courses.items():
    #     for course in c:
    #         if course not in current_bundle:
    #             remaining_courses.add(course)
    course_costs = {}
    for course in related_courses:
        new_bundle = current_bundle | {course}
        total_cover = 0
        partial_cover = 0
        for s, c in student_courses.items():
            if course in c:
                if c.issubset(new_bundle):
                    total_cover += 1
                else:
                    partial_cover += 1
        course_costs[course] = (total_cover, partial_cover)
    return course_costs

def make_new_bundle(stu, nmax):
    """
    Create a new bundle of courses.

    This function generates a bundle of courses based on student enrolments 
    and related courses. The bundle is created by starting with the course 
    the most students are enrolled in and then adding related courses until 
    the bundle reaches the specified maximum number of courses.

    Args:
        stu (dict): A dictionary containing student course enrollment data.
        nmax (int, optional): The maximum number of courses in the bundle. 

    Returns:
        set: A set of course names representing the new bundle.
    """
    courses = count_course_enrollments(stu)
    start_course = max(courses, key=courses.get)
    current_bundle = {start_course}
    # print(f"Starting with {start_course}")
    while len(current_bundle) < nmax:
        rel = get_related_courses(stu, current_bundle)
        # pprint.pp(rel)
        if not rel:
            # print("No related courses")
            break
        course_costs = get_course_costs(stu, current_bundle, rel)
        # pprint.pp(course_costs)
        # print(f"{len(course_costs)} related courses")
        best = max(course_costs, key=course_costs.get)
        if best is None:
            break
        current_bundle.add(best) 
    # print(f"Bundle: {current_bundle}")
    return current_bundle

def clear_stu(stu, bundle):
    """
    Remove students from the student dictionary who are completely covered by the bundle.
    """
    del_stu = set()
    for s, c in stu.items():
        if c.issubset(bundle):
            del_stu.add(s)
    for s in del_stu:
        del stu[s]

def main():
    """Main function to process command line arguments and run the algorithm."""
    parser = argparse.ArgumentParser(description='Create optimized quiz bundles.')
    parser.add_argument('input_file', help='Path to the CSV file with student quiz requirements')
    parser.add_argument('--verbose', '-v', action='store_true', help='Print detailed statistics')
    parser.add_argument('--nmax', '-n', type=int, default=15, help='Maximum number of quizzes in each bundle')
    parser.add_argument('--bundles', '-b', type=int, default=15, help='Maximum number of bundles')
    args = parser.parse_args()

    stu = create_student_courses_dict(args.input_file)
    orig_stu = stu.copy()
    count = 0
    all_bundles = []
    while stu and count < args.bundles:
        print(f"Remaining: {len(stu)} students")
        bundle = make_new_bundle(stu, args.nmax)
        clear_stu(stu, bundle)
        count += 1
        all_bundles.append(bundle)

    if stu:
        print(f"Could not bundle {len(stu)} students")
        for s, c in stu.items():
            print(f"{s}: {c}")
    print(f"Final bundling with {len(all_bundles)} bundles:")
    count = 0
    with open("bundles.csv", "w") as file:
        for b in all_bundles:
            file.write(f"{count},{','.join(map(str, b))}\n")
            count += 1
    with open("stu_bundle_assign.csv", "w") as file:
        for s, c in orig_stu.items():
            count = 0
            bundles = []
            for i, b in enumerate(all_bundles):
                if c.issubset(b):
                    count += 1
                    bundles.append(i)
                    # print(f"{s}: {i} ({b})")
            file.write(f"{s},{','.join(map(str, bundles))}\n")
    print("Done")

if __name__ == '__main__':
    main()