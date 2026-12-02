"""
Data pools for realistic Indian demo dataset.
Provides names, localities, cities, pincodes, books, notices, events, and staff configurations.
"""

REGIONAL_DISTRIBUTION = {
    'gujarat': {
        'weight': 0.60,
        'cities': ["Ahmedabad", "Surat", "Vadodara", "Rajkot", "Gandhinagar", "Bhavnagar", "Jamnagar", "Junagadh", "Anand", "Nadiad"],
        'state': 'Gujarat',
        'pincode_prefix': '38'
    },
    'north_india': {
        'weight': 0.25,
        'cities': [
            ("Lucknow", "Uttar Pradesh", "2260"),
            ("Jaipur", "Rajasthan", "3020"),
            ("Indore", "Madhya Pradesh", "4520"),
            ("Bhopal", "Madhya Pradesh", "4620"),
            ("Chandigarh", "Punjab", "1600"),
            ("Ludhiana", "Punjab", "1410"),
            ("Amritsar", "Punjab", "1430"),
            ("Delhi", "Delhi", "1100"),
            ("Noida", "Uttar Pradesh", "2013"),
            ("Gurgaon", "Haryana", "1220"),
            ("Kanpur", "Uttar Pradesh", "2080"),
            ("Agra", "Uttar Pradesh", "2820"),
            ("Varanasi", "Uttar Pradesh", "2210"),
            ("Gwalior", "Madhya Pradesh", "4740")
        ]
    },
    'other_india': {
        'weight': 0.15,
        'cities': [
            ("Mumbai", "Maharashtra", "4000"),
            ("Pune", "Maharashtra", "4110"),
            ("Nagpur", "Maharashtra", "4400"),
            ("Chennai", "Tamil Nadu", "6000"),
            ("Coimbatore", "Tamil Nadu", "6410"),
            ("Kolkata", "West Bengal", "7000"),
            ("Hyderabad", "Telangana", "5000"),
            ("Kochi", "Kerala", "6820"),
            ("Bangalore", "Karnataka", "5600"),
            ("Mysore", "Karnataka", "5700")
        ]
    }
}

GUJARATI_MALE_FIRST = [
    "Aarav", "Ved", "Jay", "Meet", "Parth", "Vraj", "Dhruv", "Harsh", "Yash", "Dev",
    "Krishna", "Kiaan", "Reyansh", "Nirvaan", "Aryan", "Vivaan", "Kunal", "Nirav", "Chirag", "Manav",
    "Bhavin", "Hardik", "Jayesh", "Kirit", "Mehul", "Ronak", "Samir", "Tushar", "Vipul", "Yuvraj",
    "Bhavesh", "Dhaval", "Fenil", "Gaurav", "Hitesh", "Jignesh", "Kalpesh", "Maulik", "Nikunj", "Pratik",
    "Rahul", "Sagar", "Umesh", "Vishal", "Kaushal", "Darshan", "Rushil", "Tirth", "Vandan", "Yagnik",
    "Ashok", "Bharat", "Chetan", "Dipen", "Girish", "Hemant", "Ishwar", "Kamlesh", "Mukesh", "Nilesh",
    "Pankaj", "Paresh", "Rajesh", "Ramesh", "Sanjay", "Shailesh", "Sunil", "Tarun", "Vijay", "Yogesh"
]

GUJARATI_FEMALE_FIRST = [
    "Hetvi", "Kavya", "Jiya", "Riya", "Dhruvi", "Dhwani", "Foram", "Hiral", "Isha", "Janvi",
    "Komal", "Krisha", "Nidhi", "Pooja", "Priya", "Rucha", "Saloni", "Shruti", "Vidhi", "Zeel",
    "Aarti", "Bhavika", "Charmi", "Dhruti", "Falguni", "Hetal", "Jinal", "Krupali", "Mansi", "Nayana",
    "Palak", "Rachna", "Riddhi", "Sneha", "Tanvi", "Trusha", "Urvi", "Vaishnavi", "Yashvi", "Zalak",
    "Ankita", "Bhumika", "Dhara", "Esha", "Gopi", "Hasti", "Jalpa", "Khyati", "Lipi", "Mahima",
    "Alpa", "Bina", "Daksha", "Geeta", "Hansha", "Ila", "Jayshree", "Kokila", "Meena", "Neeta",
    "Pragna", "Rekha", "Sarla", "Shobha", "Usha", "Varsha", "Meera", "Swati", "Kavita", "Dipti"
]

GUJARATI_SURNAME = [
    "Patel", "Shah", "Mehta", "Desai", "Trivedi", "Bhatt", "Pandya", "Modi", "Gandhi", "Raval",
    "Joshi", "Vyas", "Thakkar", "Amin", "Solanki", "Chauhan", "Rathod", "Parikh", "Sanghvi", "Doshi",
    "Jain", "Chokshi", "Buch", "Panchal", "Darji", "Prajapati", "Dave", "Parmar", "Makwana", "Vaghela",
    "Chaudhary", "Mistry", "Kothari", "Soni", "Bhavsar", "Gajjar", "Purohit", "Shastri", "Upadhyay", "Yagnik",
    "Gohil", "Zala", "Jadeja", "Barot", "Maniar", "Kapadia", "Somani", "Vora", "Shroff", "Nanavati"
]

NORTH_MALE_FIRST = [
    "Aarav", "Aditya", "Advait", "Akash", "Aman", "Aniket", "Arjun", "Arnav", "Atharva", "Ayush",
    "Chirag", "Devansh", "Dhruv", "Harsh", "Ishaan", "Karan", "Kartik", "Kabir", "Krishna", "Manav",
    "Neel", "Nikhil", "Om", "Pranav", "Raghav", "Rohan", "Rudra", "Sahil", "Shaurya", "Siddharth",
    "Tanmay", "Tejas", "Vedant", "Vivaan", "Yash", "Abhinav", "Akshat", "Ansh", "Aryan", "Dev",
    "Gaurav", "Kunal", "Madhav", "Naman", "Parth", "Ritvik", "Samar", "Shivansh", "Ujjwal", "Vansh",
    "Yuvraj", "Aarush", "Anay", "Arya", "Daksh", "Harshil", "Krish", "Lakshya", "Manas", "Pranshu",
    "Rishi", "Rudransh", "Sarthak", "Alok", "Amit", "Anand", "Deepak", "Manish", "Pradeep", "Rajeev",
    "Sanjay", "Sanjeev", "Satish", "Sudhir", "Vikas", "Vinay", "Vivek", "Ashish", "Hemant", "Naveen"
]

NORTH_FEMALE_FIRST = [
    "Aadya", "Aanya", "Aditi", "Ahana", "Aishwarya", "Ananya", "Anika", "Anjali", "Arya", "Avni",
    "Diya", "Divya", "Gauri", "Ishita", "Kavya", "Kiara", "Kritika", "Meera", "Myra", "Nandini",
    "Navya", "Pari", "Pooja", "Priya", "Riya", "Saanvi", "Sara", "Shreya", "Siya", "Sneha",
    "Tanya", "Trisha", "Vanshika", "Vedika", "Zara", "Aarohi", "Akshara", "Anvi", "Aaradhya", "Bhavya",
    "Dhriti", "Eesha", "Ira", "Jiya", "Mahi", "Nitya", "Ojaswini", "Pihu", "Tara", "Vanya",
    "Yashika", "Zoya", "Charvi", "Anamika", "Archana", "Garima", "Geetanjali", "Kirti", "Madhavi", "Mamta",
    "Neelam", "Poonam", "Pratibha", "Renu", "Ritu", "Saroj", "Seema", "Shashi", "Sunita", "Suman"
]

NORTH_SURNAME = [
    "Sharma", "Verma", "Gupta", "Agarwal", "Mishra", "Tiwari", "Singh", "Yadav", "Chauhan", "Saxena",
    "Srivastava", "Pandey", "Tripathi", "Bajpai", "Shukla", "Dubey", "Rajput", "Rathore", "Shekhawat", "Bhatnagar",
    "Mathur", "Khandelwal", "Kapoor", "Khanna", "Chopra", "Malhotra", "Ahuja", "Sethi", "Arora", "Bhardwaj",
    "Bedi", "Bajaj", "Batra", "Gill", "Sidhu", "Kaur", "Goyal", "Jain", "Jindal", "Garg",
    "Mittal", "Bansal", "Singhal", "Goel", "Tyagi", "Tomar", "Chhabra", "Talwar", "Sood", "Duggal"
]

OTHER_MALE_FIRST = [
    "Omkar", "Prathamesh", "Chinmay", "Shreyas", "Karthik", "Surya", "Vikram", "Arnab", "Sourav", "Aritra",
    "Sriram", "Vamsi", "Pavan", "Akhil", "Anoop", "Jithin", "Vishnu", "Rohit", "Sagar", "Rakesh",
    "Sandeep", "Aravind", "Naveen", "Chandu", "Senthil", "Murugan", "Subhankar", "Ritwik", "Debashish", "Manpreet",
    "Gurpreet", "Harpreet", "Jaspreet", "Amrit", "Suresh", "Ramesh", "Vijay", "Ajay", "Sunil", "Anil",
    "Manoj", "Kiran", "Deepak", "Prakash", "Sanjay", "Rajesh", "Arun", "Vinod", "Anand", "Balaji",
    "Ganesh", "Hari", "Jayant", "Mahesh", "Narayanan", "Prasad", "Raghavan", "Ranganathan", "Santosh", "Saravanan",
    "Satyanarayana", "Shankar", "Sridhar", "Subramanian", "Sundar", "Swaminathan", "Venkatesh", "Vidyadhar", "Vijaykumar", "Viswanathan",
    "Abhijit", "Anirban", "Indranil", "Kaushik", "Prasenjit", "Prosenjit", "Sabyasachi", "Siddhartha", "Subrata", "Tanmoy"
]

OTHER_FEMALE_FIRST = [
    "Sai", "Shravani", "Lakshmi", "Meenakshi", "Kaviya", "Vaishnavi", "Sudha", "Aratrika", "Ipsita", "Rituparna",
    "Anwesha", "Sri Lakshmi", "Bhavya", "Padma", "Simran", "Harleen", "Gurleen", "Navneet", "Jasmeet", "Aishwarya",
    "Priyanka", "Deepa", "Kavita", "Radha", "Sangeeta", "Sushma", "Rekha", "Geeta", "Anita", "Sunita",
    "Sarita", "Nisha", "Lata", "Meena", "Sonia", "Kiran", "Sakshi", "Sharda", "Vandana", "Usha",
    "Vidya", "Bharti", "Meghna", "Ananya", "Anupama", "Aparna", "Chitra", "Deepthi", "Gayathri", "Geetha",
    "Jayanthi", "Kalpana", "Kalyani", "Lavanya", "Malathi", "Manjula", "Nalini", "Padmavathi", "Pavithra", "Prabhavathi",
    "Rajalakshmi", "Revathi", "Sandhya", "Saraswathi", "Sasikala", "Sowmya", "Sridevi", "Sujatha", "Sumathi", "Surekha",
    "Swapna", "Umadevi", "Vasantha", "Vijaya", "Yamuna", "Debolina", "Madhurima", "Mousumi", "Payel", "Soma"
]

OTHER_SURNAME = [
    "Deshmukh", "Kulkarni", "Joshi", "Patil", "Pawar", "More", "Jadhav", "Shinde", "Gaikwad", "Bhosale",
    "Kale", "Iyer", "Iyengar", "Subramaniam", "Krishnan", "Raman", "Natarajan", "Pillai", "Menon", "Nair",
    "Banerjee", "Chatterjee", "Mukherjee", "Ghosh", "Bose", "Sen", "Roy", "Das", "Dutta", "Sengupta",
    "Reddy", "Rao", "Naidu", "Chowdary", "Sarma", "Varma", "Prasad", "Kurup", "Warrier", "Nambiar",
    "Hegde", "Gowda", "Shetty", "Kamath", "Bhat", "Pai", "Kamat", "Prabhu", "Chavan", "Kadam",
    "Sawant", "Salvi", "Mahajan", "Tambe", "Karkhanis", "Bapat", "Gokhale", "Ranade", "Kelkar", "Chiplunkar",
    "Bhattacharya", "Chakraborty", "Ganguly", "Maitra", "Majumdar", "Mitra", "Sanyal", "Bhaduri", "Bhowmick", "De",
    "Balasubramanian", "Gopalakrishnan", "Muthusamy", "Ramaswamy", "Venkataraman", "Viswanath", "Anand", "Acharya", "Bhandary", "Alva"
]

LOCALITIES = [
    "Navrangpura", "Satellite", "Vastrapur", "Bodakdev", "Paldi", "Maninagar", "Naranpura",
    "Ellisbridge", "Memnagar", "Thaltej", "Ghatlodia", "Chandkheda", "Sabarmati", "Ambawadi",
    "Bopal", "Prahlad Nagar", "Vepery", "Mylapore", "Koramangala", "Indiranagar", "Jayanagar",
    "Salt Lake", "Ballygunge", "Alipore", "Bandra", "Andheri", "Dadar", "Civil Lines",
    "Gomti Nagar", "Malviya Nagar"
]

OCCUPATIONS = [
    "Software Engineer", "Doctor", "Chartered Accountant", "Business Owner", "Professor",
    "Civil Engineer", "Bank Manager", "Architect", "Advocate", "Pharmacist",
    "Government Officer", "School Teacher", "Consultant", "Merchant Navy Officer",
    "Financial Analyst", "Data Scientist", "Textile Merchant", "Diamond Trader",
    "Real Estate Consultant", "Automobile Dealer", "Chemist", "Electrical Contractor"
]

BOOK_GENRES_CATEGORIES = [
    ("Mathematics", "MATH", "Mathematics text and reference books"),
    ("Physics", "PHYS", "Physics textbooks, experiments, and science references"),
    ("Chemistry", "CHEM", "Chemistry text, reactions, and laboratory manuals"),
    ("Biology", "BIO", "Botany, Zoology, and Life Sciences"),
    ("Computer Science", "CS", "Programming, Web Tech, Artificial Intelligence, and Robotics"),
    ("English Literature", "ENG-LIT", "English fiction, poetry, prose, and classics"),
    ("Hindi Literature", "HIN-LIT", "Hindi stories, novels, kavita, and drama"),
    ("Gujarati Literature", "GUJ-LIT", "Gujarati Sahitya, novels, folk tales"),
    ("Indian History", "HIST-IND", "Ancient, Medieval, and Modern Indian History"),
    ("World History", "HIST-WLD", "World Civilizations and Global Historical Events"),
    ("Geography", "GEOG", "Physical, Human, and Cartographic Geography"),
    ("Economics", "ECON", "Macro, Micro, and Indian Economic Development"),
    ("Commerce & Business", "COMM", "Accountancy, Business Studies, and Trade"),
    ("General Knowledge & Encyclopedias", "GK-ENC", "General Knowledge, Yearbooks, and Encyclopedias"),
    ("Children's Fiction", "KIDS-FIC", "Children storybooks, fairy tales, and adventures"),
    ("Biographies & Memoirs", "BIO-MEM", "Biographies of inspiring Indian and global leaders"),
    ("Environmental Science", "EVS", "Ecology, Climate Studies, and Biodiversity"),
    ("Art, Craft & Design", "ART", "Fine arts, Indian classical art, and craft manuals"),
    ("Physical Education & Sports", "SPORTS", "Athletics, sports rules, and yoga"),
    ("Philosophy & Moral Values", "PHIL", "Ethics, character education, and value education")
]

PUBLISHERS_LIST = [
    "NCERT Publications", "Oxford University Press India", "Cambridge University Press India",
    "Orient Blackswan", "National Book Trust India", "Scholastic India", "Penguin Random House India",
    "HarperCollins India", "S. Chand Publishing", "Macmillan Education India", "Ratna Sagar",
    "Pearson India", "Bloomsbury India", "Rupa Publications", "Puffin Books India",
    "Arihant Publications", "Oswaal Books", "VK Global Publications", "Dhanpat Rai Publications",
    "Laxmi Publications", "Navneet Education", "Kumar Prakashan Kendra", "Gala Publishers",
    "Cengage Learning India", "Tata McGraw Hill India", "Kalyani Publishers", "Sultan Chand & Sons",
    "Children's Book Trust", "Pratham Books", "Amar Chitra Katha", "Tulika Books",
    "Tara Books", "Eklavya Foundation", "Vakils, Feffer and Simons", "Jaico Publishing House",
    "Westland Publications", "Aleph Book Company", "Hachette India", "Vikas Publishing", "Saraswati House"
]

AUTHOR_NAMES = [
    "Rabindranath Tagore", "R. K. Narayan", "Premchand", "Ruskin Bond", "A. P. J. Abdul Kalam",
    "Sudha Murty", "Arundhati Roy", "Vikram Seth", "Amitav Ghosh", "Jhumpa Lahiri",
    "Sarojini Naidu", "Mulashankar Vyas", "Zaverchand Meghani", "Panna Lal Patel", "K. M. Munshi",
    "Govardhanram Tripathi", "Umashankar Joshi", "Suresh Joshi", "Chunilal Madia", "Dhirubhai Thaker",
    "H. C. Verma", "R. D. Sharma", "I. E. Irodov", "Hall and Knight", "S. L. Loney",
    "O. P. Tandon", "Morrison and Boyd", "Pradeep Kshetrapal", "D. C. Pandey", "P. Bahadur",
    "Bipin Chandra", "Satish Chandra", "Romila Thapar", "Ramachandra Guha", "Amartya Sen",
    "Kaushik Basu", "Bibek Debroy", "Shashi Tharoor", "Gurcharan Das", "Chetan Bhagat",
    "Anita Desai", "Kiran Desai", "Khushwant Singh", "Mulk Raj Anand", "Raja Rao",
    "Mahasweta Devi", "Ashapurna Debi", "Tara Shankar Bandopadhyay", "Bankim Chandra Chattopadhyay", "Bibhutibhushan Bandopadhyay",
    "Subramania Bharati", "Kalki Krishnamurthy", "R. K. Laxman", "Enid Blyton", "Roald Dahl",
    "Arthur Conan Doyle", "Agatha Christie", "Jules Verne", "Mark Twain", "Charles Dickens",
    "H. G. Wells", "George Orwell", "C. S. Lewis", "J. R. R. Tolkien", "Isaac Asimov",
    "Carl Sagan", "Stephen Hawking", "Richard Feynman", "Jane Goodall", "David Attenborough",
    "E. Sreedharan", "Verghese Kurien", "M. S. Swaminathan", "C. V. Raman", "S. Ramanujan",
    "Homi Bhabha", "Vikram Sarabhai", "J. C. Bose", "S. N. Bose", "Meghnad Saha"
]
