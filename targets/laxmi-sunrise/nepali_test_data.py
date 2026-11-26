#!/usr/bin/env python3
"""
Nepali sample data and generators for API rate limit testing.
"""

import random
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, List, Optional
import string

# Nepali mobile prefixes:
# Ncell: 980, 981, 982, 970
# Nepal Telecom (NTC): 984, 985, 986, 974, 975, 976
# Smart Cell: 961, 962, 963
# UTL: 972
MOBILE_PREFIXES: List[str] = [
    "980", "981", "982", "970",
    "984", "985", "986", "974", "975", "976",
    "961", "962", "963",
    "972",
]

FIRST_NAMES: List[str] = [
    "Aadesh", "Aakriti", "Aaradhya", "Aarav", "Aarohan", "Aashish", "Aastha", "Aayush",
    "Aayusha", "Abhigya", "Abhinav", "Abhishek", "Aditi", "Aditya", "Ajay", "Akash",
    "Alina", "Alisha", "Alok", "Amir", "Amit", "Amrit", "Amrita", "Anamika",
    "Anand", "Anil", "Anish", "Anisha", "Anita", "Anjali", "Anjan", "Anjana",
    "Anju", "Ankit", "Ankita", "Anmol", "Anup", "Anupam", "Anupama", "Anuradha",
    "Anurag", "Anushka", "Apeksha", "Archana", "Arjun", "Arpana", "Arun", "Aruna",
    "Aryan", "Ashim", "Ashish", "Ashma", "Ashok", "Asim", "Asmita", "Atul",
    "Avinash", "Ayush", "Babita", "Badri", "Bagish", "Bahadur", "Balkrishna", "Bandana",
    "Barsha", "Basanta", "Basudev", "Bhagwati", "Bhakta", "Bhanu", "Bharat", "Bhaskar",
    "Bhawana", "Bhim", "Bhoj", "Bhola", "Bhoomika", "Bhuban", "Bhupendra", "Bhuwan",
    "Bibek", "Bibhuti", "Bidur", "Bidya", "Bijay", "Bijaya", "Bikash", "Bikram",
    "Bimal", "Bimala", "Bina", "Bindu", "Binita", "Binod", "Bipana", "Bipin",
    "Biplav", "Biraj", "Birendra", "Bishal", "Bishnu", "Bishwa", "Bishwas", "Buddha",
    "Chandan", "Chandani", "Chandra", "Chetan", "Chetana", "Chiranjibi", "Chitra", "Chudamani",
    "Damber", "Damodar", "Darshan", "Daya", "Deepa", "Deepak", "Deependra", "Deepika",
    "Dev", "Devendra", "Devi", "Devika", "Dhan", "Dhananjay", "Dharma", "Dharmendra",
    "Dhiraj", "Dhruba", "Diksha", "Dilip", "Dinesh", "Dipak", "Dipendra", "Dipesh",
    "Dipika", "Dipti", "Diwakar", "Diwas", "Dolma", "Drona", "Durga", "Dushyant",
    "Ekta", "Elina", "Elisha", "Gagan", "Gajendra", "Ganesh", "Ganga", "Garima",
    "Gaurav", "Gauri", "Gautam", "Geeta", "Ghanashyam", "Girija", "Gita", "Gobinda",
    "Gokul", "Goma", "Gopal", "Gopi", "Gorakh", "Govinda", "Gyanendra", "Hari",
    "Harish", "Hema", "Hemanta", "Himal", "Hira", "Hom", "Indira", "Indra",
    "Isha", "Ishan", "Ishwor", "Ishwori", "Jagadish", "Jagat", "Jamuna", "Janak",
    "Janaki", "Jaya", "Jayanta", "Jeevan", "Jitendra", "Jyoti", "Kabir", "Kabita",
    "Kailash", "Kajal", "Kalpana", "Kamal", "Kamala", "Kamana", "Kamesh", "Kanchan",
    "Kanti", "Kapil", "Karan", "Karishma", "Karuna", "Kashi", "Kaushal", "Kedar",
    "Keshab", "Keshav", "Khagendra", "Khem", "Kiran", "Kishor", "Kishore", "Komal",
    "Kopila", "Koshish", "Krishna", "Kriti", "Kritika", "Kuber", "Kul", "Kumar",
    "Kumari", "Kundan", "Kunjana", "Kusum", "Lab", "Lalit", "Lalita", "Laxman",
    "Laxmi", "Lekh", "Lila", "Liladhar", "Lochana", "Lok", "Lokendra", "Lokesh",
    "Madan", "Madhav", "Madhu", "Madhukar", "Mahendra", "Mahesh", "Maheshwari", "Malati",
    "Mamata", "Man", "Mandira", "Mangal", "Mani", "Manish", "Manisha", "Manju",
    "Manoj", "Mausam", "Maya", "Meena", "Meera", "Menuka", "Milan", "Mina",
    "Mira", "Mohan", "Mona", "Monika", "Mukesh", "Mukti", "Mukunda", "Muna",
    "Nabaraj", "Nabin", "Nabina", "Nanda", "Nandini", "Narayan", "Narendra", "Naresh",
    "Nawaraj", "Neelam", "Neeraj", "Neha", "Netra", "Nidhi", "Niharika", "Nikhil",
    "Nikita", "Nilam", "Nima", "Niraj", "Nirajan", "Nirmal", "Nirmala", "Niroj",
    "Nisha", "Nishan", "Nishant", "Nita", "Nitesh", "Om", "Omkar",
    "Pabitra", "Padam", "Padma", "Palden", "Pankaj", "Parash", "Parbati", "Pashupati",
    "Pawan", "Pemba", "Phool", "Pitambar", "Pooja", "Prabha", "Prabhat", "Prabin",
    "Prabina", "Prabesh", "Pradeep", "Pradip", "Pragati", "Pragya", "Prahlad", "Prajwol",
    "Prakash", "Prakriti", "Pramila", "Pramod", "Pranav", "Pranish", "Prasanna", "Prashant",
    "Prashanti", "Pratap", "Pratik", "Pratiksha", "Pratima", "Pravin", "Preeti", "Prem",
    "Prema", "Prerana", "Prince", "Priti", "Priya", "Priyanka", "Puja", "Pukar",
    "Punam", "Punya", "Puran", "Purna", "Purnima", "Purushottam", "Pushpa", "Pushparaj",
    "Rabina", "Rabindra", "Rachana", "Radha", "Radhika", "Raghab", "Rahul", "Rajan",
    "Rajani", "Rajendra", "Rajesh", "Rajeshwari", "Rajib", "Rajiv", "Raju", "Rakesh",
    "Ram", "Rama", "Ramesh", "Ramila", "Ramita", "Ranju", "Ranjana", "Ranjit",
    "Rashmi", "Rashmita", "Ratna", "Renu", "Renuka", "Resham", "Reshma", "Rhythm",
    "Richa", "Rijan", "Rina", "Rishi", "Rishikesh", "Rita", "Ritesh", "Ritu",
    "Riya", "Riyaz", "Rohan", "Rohit", "Rojina", "Roshan", "Roshani", "Rubina",
    "Rudra", "Rupak", "Rupesh", "Sabin", "Sabina", "Sabita", "Sabitri", "Sachin",
    "Sadhana", "Sagar", "Sagarika", "Sahil", "Sailesh", "Sajana", "Sajan", "Sakar",
    "Sakshi", "Salina", "Samikshya", "Samir", "Samjhana", "Samrat", "Samriddhi", "Sanam",
    "Sandeep", "Sandesh", "Sandhya", "Sangam", "Sangita", "Sanjay", "Sanjeev", "Sanjib",
    "Sanjiv", "Sanjog", "Sanket", "Santosh", "Santoshi", "Sapana", "Sarada", "Sarala",
    "Saraswati", "Sarita", "Saroj", "Sarthak", "Sashank", "Satish", "Satyam", "Saubhagya",
    "Saugat", "Saurav", "Seema", "Shailendra", "Shakti", "Shambhu", "Shankar", "Shanti",
    "Sharda", "Sharmila", "Shashi", "Shekhar", "Shikha", "Shilpa", "Shirisha", "Shisir",
    "Shiva", "Shobha", "Shraddha", "Shree", "Shreesha", "Shrestha", "Shreya", "Shrijana",
    "Shristi", "Shruti", "Shubham", "Shyam", "Siddhartha", "Sikha", "Simran", "Sindhu",
    "Sita", "Sital", "Smriti", "Sneha", "Sohan", "Sona", "Sonam", "Sonia",
    "Sonika", "Sonu", "Srijan", "Srijana", "Subash", "Subekshya", "Subin", "Subodh",
    "Sudarshan", "Sudha", "Sudhir", "Sudip", "Sugam", "Suhana", "Sujan", "Sujata",
    "Sujit", "Sukirti", "Sulav", "Sulochana", "Suman", "Sumi", "Sumit", "Sumitra",
    "Sunaina", "Sundar", "Sunil", "Sunita", "Supriya", "Suraj", "Surendra", "Suresh",
    "Surya", "Sushant", "Sushil", "Sushila", "Sushma", "Sushmita", "Swagat", "Swastika",
    "Sweta", "Tara", "Tarun", "Tek", "Tenzing", "Thakur", "Tikaram", "Tilak",
    "Tina", "Tirtha", "Tulasi", "Tulsi", "Uday", "Uddhav", "Ujjwal", "Ujjwala",
    "Uma", "Umesh", "Unnati", "Upasana", "Upendra", "Urmila", "Usha", "Uttam",
    "Yam", "Yamuna", "Yashoda", "Yogendra", "Yogesh", "Yubaraj", "Yubraj", "Yukta",
]

LAST_NAMES: List[str] = [
    "Acharya", "Adhikari", "Amatya", "Aryal", "Awasthi", "Baidya", "Bajracharya", "Bam",
    "Baniya", "Baral", "Barma", "Basnet", "Bastola", "Bhatta", "Bhattarai", "Bhandari",
    "Bhusal", "Bhujel", "Bijukchhe", "Bista", "Bohara", "Budha", "Budhathoki", "Chaisir",
    "Chalise", "Chapagain", "Chaudhary", "Chhetri", "Chitrakar", "Dahal", "Dangal", "Dangol",
    "Darai", "Das", "Dev", "Devkota", "Dhakal", "Dhamala", "Dhami", "Dhanuk",
    "Dharel", "Dhungana", "Dhungel", "Dixit", "Dulal", "Gaire", "Gajurel",
    "Gartaula", "Gautam", "Ghale", "Gharti", "Ghimire", "Giri", "Gorkhali", "Gotame",
    "Gurung", "Gyawali", "Hamal", "Humagain", "Jha", "Jirel", "Joshi", "Kafle",
    "Kalauni", "Kandel", "Kansakar", "Karki", "Karmacharya", "Katuwal", "Kayastha", "KC",
    "Khadka", "Khanal", "Khatiwada", "Khatri", "Kharel", "Koirala", "Kuinkel", "Kunwar",
    "Kushwaha", "Lama", "Lamichhane", "Limbu", "Lohani", "Luitel", "Magar", "Maharjan",
    "Mahato", "Mainali", "Majhi", "Malla", "Manandhar", "Mandal", "Maskey", "Mishra",
    "Moktan", "Munankarmi", "Nepal", "Neupane", "Niraula", "Niroula", "Nyaupane", "Ojha",
    "Oli", "Pahadi", "Pandey", "Pandit", "Panta", "Panthi", "Parajuli", "Pariyar",
    "Pathak", "Paudel", "Phuyal", "Pokharel", "Pokhrel", "Poudel", "Pradhan", "Pradhananga",
    "Prajapati", "Prasai", "Pudasaini", "Pun", "Puri", "Pyakurel", "Rai", "Rajbhandari",
    "Rajbanshi", "Rajopadhyaya", "Rana", "Ranabhat", "Ranjitkar", "Raut", "Rawal", "Rawat",
    "Regmi", "Rijal", "Rimal", "Rokaya", "Roka", "Rupakheti", "Sagar", "Sah",
    "Sahi", "Sapkota", "Sardar", "Saud", "Sedhain", "Sen", "Shah", "Shahi",
    "Shakya", "Sharma", "Sherchan", "Sherpa", "Shilpakar", "Shrestha", "Sigdel", "Silwal",
    "Simkhada", "Singh", "Sitaula", "Siwakoti", "Soti", "Subba", "Subedi", "Sunar",
    "Suwal", "Tamang", "Tamrakar", "Tandan", "Thakali", "Thakuri", "Thapa", "Tharu",
    "Thulung", "Timalsina", "Timsina", "Tiwari", "Tripathi", "Tuladhar", "Upreti", "Upadhyay",
    "Vaidya", "Wagle", "Yadav", "Yonjan", "Zimba",
]

COMMON_PASSWORDS: List[str] = [
    # Common Nepal-themed & general passwords
    "nepal123", "Nepal@123", "nepal@123", "nepal#123", "Nepal1234",
    "nepal2024", "nepal2025", "nepal2026", "nepal2081", "nepal2082",
    "nepal@2024", "nepal@2025", "nepal@2026", "nepal@home", "nepali123",
    "nepali@123", "Nepali@123", "jaynepal123", "JayNepal@1", "meroNepal1",
    "ilovenepal", "Nepal@1234", "nepal12345", "nepal!123", "nepal$123",
    # Cities & places
    "kathmandu123", "Kathmandu@1", "kathmandu@123", "kathmandu2024", "kathmandu2025",
    "kathmandu@home", "ktm12345", "ktm@2025", "ktm@2026", "Ktm@1234",
    "pokhara123", "Pokhara@123", "pokhara@123", "pokhara2025", "pkr@1234",
    "lalitpur123", "Lalitpur@1", "patan1234", "bhaktapur123", "Bhaktapur@1",
    "biratnagar123", "chitwan123", "butwal123", "dharan123", "birgunj123",
    "hetauda123", "janakpur123", "nepalgunj123", "dhangadhi123", "itahari123",
    "gorkha123", "lumbini123", "mustang123", "manang123", "ilam1234",
    # Landmarks, mountains & culture
    "everest123", "Everest@123", "sagarmatha123", "Sagarmatha@1", "himalaya123",
    "Himalaya@1", "annapurna123", "machhapuchhre1", "pashupati123", "swayambhu1",
    "boudha123", "manakamana1", "muktinath1", "phewa1234", "rara@1234",
    "namaste123", "Namaste@123", "namaste@123", "Namaste2025", "dhanyabad1",
    "dashain123", "Dashain@2082", "tihar@123", "teej@1234", "losar@123",
    "buddha123", "Buddha@123", "khukuri123", "dhaka@123", "momo@1234",
    # Banking / app-specific patterns
    "laxmi123", "Laxmi@123", "laxmi@123", "laxmi2025", "laxmi2026",
    "sunrise123", "Sunrise@123", "sunrise@123", "sunrise2025", "laxmisunrise1",
    "LaxmiSunrise@1", "lsbl@1234", "Lsbl@2025", "ebanking1", "mbanking1",
    "bank@1234", "Bank@2025", "savings123", "account123", "pin123456",
    # Common global & keyboard passwords
    "password123", "Password@1", "Password123", "password@123", "P@ssw0rd",
    "P@ssword123", "Pass@1234", "12345678", "123456789", "1234567890",
    "87654321", "11223344", "00000000", "qwerty123", "Qwerty@123",
    "qwertyuiop", "asdf1234", "zxcv1234", "admin123", "Admin@123",
    "admin@123", "user1234", "User@1234", "test1234", "Test@1234",
    "welcome123", "Welcome@1", "mobile123", "Mobile@123", "login1234",
    # Nepali names & phrases with numbers/symbols
    "aarav@123", "Aarav@2025", "aayush123", "anisha@123", "arjun@123",
    "ashish123", "bibek@123", "bikash123", "binod@123", "bishal123",
    "deepak@123", "dinesh123", "dipendra1", "ganesh@123", "gita@1234",
    "hari@1234", "kiran@123", "krishna123", "laxman@123", "madhav123",
    "mahesh@123", "manish123", "manoj@123", "milan@123", "nabin@123",
    "narayan123", "nirmal@123", "nisha@123", "pooja@123", "prakash123",
    "pramod@123", "prashant1", "pratik@123", "priya@123", "puja@1234",
    "radha@123", "rajan@123", "rajesh123", "ramesh@123", "resham123",
    "rohan@123", "roshan123", "sabina@123", "sachin123", "sagar@123",
    "samir@123", "sandeep123", "sanjay@123", "santosh123", "sarita@123",
    "saroj@123", "shankar123", "shiva@123", "shreya@123", "shyam@123",
    "sita@1234", "subash@123", "sudip@123", "sujan@123", "suman@123",
    "sunil@123", "sunita@123", "suraj@123", "suresh123", "sushil@123",
    "tara@1234", "umesh@123", "meroghar1", "merodesh1", "sathibhai1",
    "aama@1234", "baba@1234", "family@123", "Nepal@9841", "Ktm@9801",
]

PASSWORD_PLACES: List[str] = [
    "kathmandu", "pokhara", "lalitpur", "bhaktapur", "biratnagar", "chitwan",
    "butwal", "dharan", "birgunj", "hetauda", "janakpur", "nepalgunj",
    "dhangadhi", "itahari", "gorkha", "lumbini", "mustang", "manang",
    "ilam", "everest", "himalaya", "sagarmatha", "annapurna", "phewa",
    "rara", "patan", "kirtipur", "banepa", "damak", "bharatpur",
    "tansen", "bandipur", "nagarkot", "dhulikhel", "solukhumbu", "rasuwa",
    "baglung", "palpa", "syangja", "tanahun", "kaski", "kavre",
    "sindhuli", "makwanpur", "kailali", "kanchanpur", "jhapa", "morang",
    "sunsari", "dolakha", "jumla", "dolpa", "koshi", "gandaki",
    "karnali", "bagmati", "narayani", "begnas", "bhairahawa", "tulsipur",
    "ghorahi", "thamel", "baneshwor", "lazimpat", "jhamsikhel", "sanepa",
    "koteshwor", "chabahil", "kalanki", "balaju", "maharajgunj", "ktm", "pkr", "brt",
]

PASSWORD_WORDS: List[str] = [
    "nepal", "nepali", "namaste", "dashain", "tihar", "losar", "buddha",
    "laxmi", "sunrise", "khukuri", "gurkha", "sathi", "mero", "hamro",
    "parivar", "ghar", "desh", "himal", "pashupati", "manakamana",
    "muktinath", "janaki", "swayambhu", "boudha", "dharahara", "machhapuchhre",
    "kalinchowk", "pathibhara", "gosaikunda", "tilicho", "langtang", "chiyapani",
    "dalbhat", "selroti", "gundruk", "sarangi", "madal", "dhaka",
    "topi", "gurans", "danphe", "yeti", "sherpa", "surya",
    "chandra", "tarai", "pahad", "khumbu", "barahi", "devghat",
    "bank", "ebank", "mbank", "wallet", "saving", "account",
]

NEPALI_MONTHS: List[str] = [
    "baisakh", "jestha", "asar", "shrawan", "bhadra", "ashwin",
    "kartik", "mangsir", "poush", "magh", "falgun", "chaitra",
]

PASSWORD_PREFIXES: List[str] = [
    "mero", "hamro", "jay", "jai", "ramro", "shubha", "my", "love",
    "ilove", "hello", "welcome", "real", "its", "iam", "only", "sweet",
    "lucky", "happy", "proud", "shree", "om", "super", "mr", "miss",
]

PASSWORD_SUFFIX_WORDS: List[str] = [
    "nepal", "ktm", "pkr", "home", "life", "love", "star", "king",
    "queen", "hero", "pro", "bank", "pass", "user", "bhai", "dai",
    "didi", "kaji", "babu", "rock", "boy", "girl", "work", "zone",
]

PASSWORD_SEPARATORS: List[str] = ["", "@", "#", "_", "!", "$", ".", "-"]

PASSWORD_TRAILING_SYMBOLS: List[str] = ["", "!", "@", "#", "$", "*", "&"]

_LEET_MAP = str.maketrans({"a": "@", "A": "4", "e": "3", "E": "3", "i": "1", "I": "1", "o": "0", "O": "0", "s": "$", "S": "$"})


def _apply_case(word: str) -> str:
    style = random.randint(0, 4)
    if style == 0:
        return word.lower()
    if style == 1:
        return word.capitalize()
    if style == 2 and len(word) <= 5:
        return word.upper()
    if style == 3:
        return word[:1].upper() + word[1:].lower()
    return word.lower()


def _to_leetspeak(word: str) -> str:
    chars = list(word.capitalize())
    for idx, ch in enumerate(chars):
        if ch in _LEET_MAP and random.random() < 0.65:
            chars[idx] = ch.translate(_LEET_MAP)
    return "".join(chars)


def _random_numeric_token() -> str:
    choice = random.randint(0, 7)
    if choice == 0:
        return random.choice(["123", "1234", "12345", "321", "007", "111", "777", "999", "1122", "1212", "2468", "1357"])
    if choice == 1:
        return str(random.randint(1955, 2026))
    if choice == 2:
        return str(random.randint(2015, 2083))
    if choice == 3:
        return f"{random.randint(10, 9999)}"
    if choice == 4:
        return f"{random.randint(1, 31):02d}{random.randint(1, 12):02d}"
    if choice == 5:
        return f"{random.choice(['984', '980', '981', '985', '986', '974'])}{random.randint(0, 9)}"
    if choice == 6:
        return f"{random.randint(100, 999)}{random.randint(10, 99)}"
    return f"{random.randint(0, 99):02d}{random.randint(0, 99):02d}"


@dataclass
class NepaliUserData:
    """Generate realistic Nepali user data."""

    MOBILE_PREFIXES = MOBILE_PREFIXES
    FIRST_NAMES = FIRST_NAMES
    LAST_NAMES = LAST_NAMES
    COMMON_PASSWORDS = COMMON_PASSWORDS

    @classmethod
    def generate_mobile(cls) -> str:
        """Generate realistic Nepali mobile number (10 digits starting with 98/97/96)."""
        prefix = random.choice(cls.MOBILE_PREFIXES)
        suffix = "".join(str(random.randint(0, 9)) for _ in range(7))
        return f"{prefix}{suffix}"

    @classmethod
    def generate_name(cls) -> str:
        """Generate realistic Nepali full name."""
        first = random.choice(cls.FIRST_NAMES)
        last = random.choice(cls.LAST_NAMES)
        return f"{first} {last}"

    @classmethod
    def generate_password(cls) -> str:
        """Generate a realistic, varied Nepali password (minimum 8 characters)."""
        pattern = random.randint(0, 13)
        sep1 = random.choice(PASSWORD_SEPARATORS)
        sep2 = random.choice(PASSWORD_SEPARATORS)
        num = _random_numeric_token()
        tail = random.choice(PASSWORD_TRAILING_SYMBOLS)

        if pattern == 0:
            candidate = random.choice(cls.COMMON_PASSWORDS)
        elif pattern == 1:
            # FirstName + sep + digits + tail (e.g., Aarav@2058!)
            word = _apply_case(random.choice(cls.FIRST_NAMES))
            candidate = f"{word}{sep1}{num}{tail}"
        elif pattern == 2:
            # FirstName + sep + LastName + digits + tail (e.g., Sita_Thapa98!)
            first = _apply_case(random.choice(cls.FIRST_NAMES))
            last = _apply_case(random.choice(cls.LAST_NAMES))
            candidate = f"{first}{sep1}{last}{num}{tail}"
        elif pattern == 3:
            # Place/cultural word + sep + digits + tail (e.g., Pokhara#2082)
            base = _apply_case(random.choice(PASSWORD_PLACES + PASSWORD_WORDS))
            candidate = f"{base}{sep1}{num}{tail}"
        elif pattern == 4:
            # Prefix + sep + Word/Place/Name + sep + digits (e.g., Mero_Nepal@4812)
            prefix = _apply_case(random.choice(PASSWORD_PREFIXES))
            word = _apply_case(random.choice(PASSWORD_WORDS + PASSWORD_PLACES + cls.FIRST_NAMES))
            candidate = f"{prefix}{sep1}{word}{sep2}{num}"
        elif pattern == 5:
            # FirstName + sep + Place + digits + tail (e.g., Bikash@Ktm2081)
            first = _apply_case(random.choice(cls.FIRST_NAMES))
            place = _apply_case(random.choice(PASSWORD_PLACES))
            candidate = f"{first}{sep1}{place}{num}{tail}"
        elif pattern == 6:
            # LastName + sep + FirstName + sep + digits (e.g., Adhikari.Rohan99)
            last = _apply_case(random.choice(cls.LAST_NAMES))
            first = _apply_case(random.choice(cls.FIRST_NAMES))
            candidate = f"{last}{sep1}{first}{sep2}{num}"
        elif pattern == 7:
            # Initial + sep + LastName + sep + digits + tail (e.g., S.Shrestha@1997!)
            initial = random.choice(cls.FIRST_NAMES)[0].upper()
            last = _apply_case(random.choice(cls.LAST_NAMES))
            candidate = f"{initial}{sep1}{last}{sep2}{num}{tail}"
        elif pattern == 8:
            # FirstName + LastInitial + sep + digits + tail (e.g., AnjaliK@2025!)
            first = _apply_case(random.choice(cls.FIRST_NAMES))
            last_initial = random.choice(cls.LAST_NAMES)[0].upper()
            candidate = f"{first}{last_initial}{sep1}{num}{tail}"
        elif pattern == 9:
            # FirstName/Word + sep + NepaliMonth + digits (e.g., Ramesh_Baisakh2055)
            base = _apply_case(random.choice(cls.FIRST_NAMES + PASSWORD_WORDS))
            month = _apply_case(random.choice(NEPALI_MONTHS))
            candidate = f"{base}{sep1}{month}{num}"
        elif pattern == 10:
            # FirstName + sep + SuffixWord + sep + digits (e.g., Kiran@Dai123)
            first = _apply_case(random.choice(cls.FIRST_NAMES))
            suffix = _apply_case(random.choice(PASSWORD_SUFFIX_WORDS))
            candidate = f"{first}{sep1}{suffix}{sep2}{num}"
        elif pattern == 11:
            # Digits + sep + Name/Place + tail (e.g., 2082@Kathmandu!)
            base = _apply_case(random.choice(cls.FIRST_NAMES + PASSWORD_PLACES + PASSWORD_WORDS))
            candidate = f"{num}{sep1}{base}{tail}"
        elif pattern == 12:
            # CulturalWord + sep + Place/Word + digits + tail (e.g., Himal_Gurans77#)
            w1 = _apply_case(random.choice(PASSWORD_WORDS))
            w2 = _apply_case(random.choice(PASSWORD_PLACES + PASSWORD_WORDS))
            candidate = f"{w1}{sep1}{w2}{num}{tail}"
        else:
            # Leetspeak(Name/Word) + sep + digits + tail (e.g., N3p@l@2026!)
            raw = random.choice(cls.FIRST_NAMES + PASSWORD_WORDS + PASSWORD_PLACES)
            leet = _to_leetspeak(raw)
            candidate = f"{leet}{sep1}{num}{tail}"

        while len(candidate) < 8:
            candidate += str(random.randint(0, 9))
        return candidate

    @classmethod
    def generate_otp(cls) -> str:
        """Generate 6-digit OTP."""
        return "".join(str(random.randint(0, 9)) for _ in range(6))

    @classmethod
    def generate_dob(cls) -> str:
        """Generate realistic date of birth (YYYY-MM-DD)."""
        start_date = date(1955, 1, 1)
        end_date = date(2005, 12, 31)
        random_days = random.randint(0, (end_date - start_date).days)
        return (start_date + timedelta(days=random_days)).isoformat()

    @classmethod
    def generate_amount(cls) -> str:
        """Generate realistic account balance amount."""
        return str(random.randint(1000, 500000))

    @classmethod
    def generate_user(
        cls,
        mobile_number: Optional[str] = None,
        account_holder_name: Optional[str] = None,
        password: Optional[str] = None,
        otp: Optional[str] = None,
        date_of_birth: Optional[str] = None,
        account_balance: Optional[str] = None,
    ) -> Dict[str, str]:
        """Generate one complete Nepali user test record."""
        return {
            "mobileNumber": mobile_number or cls.generate_mobile(),
            "accountHolderName": account_holder_name or cls.generate_name(),
            "password": password or cls.generate_password(),
            "otp": otp or cls.generate_otp(),
            "dateOfBirth": date_of_birth or cls.generate_dob(),
            "accountBalance": account_balance or cls.generate_amount(),
        }

    @classmethod
    def generate_dataset(
        cls,
        count: int,
        mobile_number: Optional[str] = None,
        account_holder_name: Optional[str] = None,
        password: Optional[str] = None,
        otp: Optional[str] = None,
        date_of_birth: Optional[str] = None,
        account_balance: Optional[str] = None,
    ) -> List[Dict[str, str]]:
        """Generate `count` random Nepali user records with unique mobile numbers and passwords (unless overridden)."""
        dataset: List[Dict[str, str]] = []
        used_mobiles = set()
        used_passwords = set()

        for _ in range(count):
            if mobile_number is None:
                mobile = cls.generate_mobile()
                while mobile in used_mobiles:
                    mobile = cls.generate_mobile()
                used_mobiles.add(mobile)
            else:
                mobile = mobile_number

            if password is None:
                pwd = cls.generate_password()
                attempts = 0
                while pwd in used_passwords and attempts < 50:
                    pwd = cls.generate_password()
                    attempts += 1
                if pwd in used_passwords:
                    pwd = f"{pwd}{random.randint(1000, 9999)}"
                used_passwords.add(pwd)
            else:
                pwd = password

            # seq = string.ascii_letters +  string.punctuation + string.digits
            # pwd = "".join([i for i in range(20) for i in random.choice(seq)])

            dataset.append(
                cls.generate_user(
                    mobile_number=mobile,
                    account_holder_name=account_holder_name,
                    password=pwd,
                    otp=otp,
                    date_of_birth=date_of_birth,
                    account_balance=account_balance,
                )
            )

        return dataset
