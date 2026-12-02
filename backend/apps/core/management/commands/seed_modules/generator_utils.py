"""
Helper generators for regional identity: names, addresses, contacts, and family structures.
"""
import random
from ..seed_data_pools import (
    REGIONAL_DISTRIBUTION,
    GUJARATI_MALE_FIRST,
    GUJARATI_FEMALE_FIRST,
    GUJARATI_SURNAME,
    NORTH_MALE_FIRST,
    NORTH_FEMALE_FIRST,
    NORTH_SURNAME,
    OTHER_MALE_FIRST,
    OTHER_FEMALE_FIRST,
    OTHER_SURNAME,
    LOCALITIES,
    OCCUPATIONS
)

def pick_region(rng: random.Random) -> str:
    r = rng.random()
    if r < 0.60:
        return 'gujarat'
    elif r < 0.85:
        return 'north_india'
    else:
        return 'other_india'

def pick_staff_region(rng: random.Random) -> str:
    # Staff allows up to 40% outside Gujarat
    r = rng.random()
    if r < 0.60:
        return 'gujarat'
    elif r < 0.85:
        return 'north_india'
    else:
        return 'other_india'

def pick_surname_for_region(region: str, rng: random.Random) -> str:
    if region == 'gujarat':
        return rng.choice(GUJARATI_SURNAME)
    elif region == 'north_india':
        return rng.choice(NORTH_SURNAME)
    else:
        return rng.choice(OTHER_SURNAME)

def pick_first_name(gender: str, region: str, rng: random.Random) -> str:
    if region == 'gujarat':
        return rng.choice(GUJARATI_MALE_FIRST if gender == 'MALE' else GUJARATI_FEMALE_FIRST)
    elif region == 'north_india':
        return rng.choice(NORTH_MALE_FIRST if gender == 'MALE' else NORTH_FEMALE_FIRST)
    else:
        return rng.choice(OTHER_MALE_FIRST if gender == 'MALE' else OTHER_FEMALE_FIRST)

def generate_address(region: str, rng: random.Random) -> dict:
    house_no = f"{rng.choice(['A', 'B', 'C', 'D'])}-{rng.randint(101, 909)}"
    locality = rng.choice(LOCALITIES)
    if region == 'gujarat':
        city = rng.choice(REGIONAL_DISTRIBUTION['gujarat']['cities'])
        state = 'Gujarat'
        pincode = f"38{rng.randint(1000, 9999)}"
    elif region == 'north_india':
        city_info = rng.choice(REGIONAL_DISTRIBUTION['north_india']['cities'])
        city, state, pin_pref = city_info
        pincode = f"{pin_pref}{rng.randint(10, 99)}"
    else:
        city_info = rng.choice(REGIONAL_DISTRIBUTION['other_india']['cities'])
        city, state, pin_pref = city_info
        pincode = f"{pin_pref}{rng.randint(10, 99)}"
    
    address_line1 = f"{house_no}, {locality}"
    address_line2 = f"Near {rng.choice(['Station Road', 'Circle', 'Crossroads', 'Temple', 'Park', 'Town Hall', 'Highway'])}"
    return {
        'address_line1': address_line1,
        'address_line2': address_line2,
        'city': city,
        'state': state,
        'postal_code': pincode,
        'full_text': f"{address_line1}, {address_line2}, {city}, {state} {pincode}"
    }

class UniqueGenerator:
    def __init__(self, rng: random.Random):
        self.rng = rng
        self.used_mobiles = set()
        self.used_student_names = set() # (first_name, last_name)
        self.used_emails = set()

    def generate_mobile(self) -> str:
        # 10 digits starting with 7, 8, or 9
        for _ in range(10000):
            first = self.rng.choice(['7', '8', '9'])
            rest = "".join(self.rng.choice('0123456789') for _ in range(9))
            mobile = f"{first}{rest}"
            if mobile not in self.used_mobiles:
                self.used_mobiles.add(mobile)
                return mobile
        raise RuntimeError("Mobile number pool exhausted!")

    def generate_email(self, first_name: str, last_name: str) -> str:
        base = f"{first_name.lower().replace(' ', '')}.{last_name.lower().replace(' ', '')}"
        email = f"{base}@example.com"
        suffix = 1
        while email in self.used_emails:
            email = f"{base}{suffix}@example.com"
            suffix += 1
        self.used_emails.add(email)
        return email

    def generate_unique_student_name(self, gender: str, region: str, surname: str) -> tuple[str, str]:
        for attempt in range(20):
            first_name = pick_first_name(gender, region, self.rng)
            if (first_name, surname) not in self.used_student_names:
                self.used_student_names.add((first_name, surname))
                return first_name, surname
        raise RuntimeError(f"Student name pool collision exhausted after 20 retries for ({region}, {surname})")
