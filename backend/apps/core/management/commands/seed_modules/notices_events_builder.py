"""
Step 9: Notices (25) and Events (15).
Varied statuses, realistic dates and Markdown bodies.
"""
import datetime
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import transaction

User = get_user_model()

NOTICES_SPEC = [
    ("Parent-Teacher Meeting (PTM) Term 2 Schedule", "Detailed schedule and slot booking instructions for upcoming Parent-Teacher Meeting.", ["PARENT", "TEACHER"], "PUBLISHED", -5, 10),
    ("Diwali Vacation Announcement 2026", "School will remain closed from Nov 6 to Nov 20 on account of Diwali festivities.", ["STUDENT", "PARENT", "TEACHER", "STAFF"], "PUBLISHED", -20, 5),
    ("Fee Deadline Extension for Instalment #3", "The last date for payment of fee instalment 3 has been extended without late fine.", ["PARENT"], "PUBLISHED", -15, 2),
    ("Annual Sports Day & Athletic Meet 2026", "Registrations open for track and field events. House captains to submit team rosters.", ["STUDENT", "TEACHER"], "PUBLISHED", -10, 15),
    ("Unit Test 2 Timetable & Syllabus Guidelines", "Please find the comprehensive syllabus and examination schedule for all classes.", ["STUDENT", "PARENT", "TEACHER"], "PUBLISHED", -8, 20),
    ("National Library Week Celebrations & Book Fair", "Special book reading sessions, author interactions, and discount book fair.", ["STUDENT", "TEACHER"], "PUBLISHED", -12, 1),
    ("Staff Monthly Academic Review Meeting", "Mandatory staff council meeting in the school auditorium.", ["TEACHER", "STAFF"], "PUBLISHED", -3, 4),
    ("Grand Alumni Homecoming Meet 2026", "Inviting all graduating batches for an evening of memories and networking.", ["STUDENT", "STAFF"], "PUBLISHED", -25, 30),
    ("Science & Innovation Exhibition 2026", "Call for working models and experimental exhibits from Classes 6 to 12.", ["STUDENT", "TEACHER"], "PUBLISHED", -14, 18),
    ("Winter Uniform Transition Circular", "Mandatory transition to official winter blazer and cardigan from December 1st.", ["STUDENT", "PARENT"], "PUBLISHED", -7, 25),
    ("Interschool Debate & Elocution Competition", "Selected student speakers to represent the school at the National Youth Parliamentary.", ["STUDENT", "TEACHER"], "PUBLISHED", -18, 5),
    ("Bus Route No. 7 & 12 Revised Timings", "Notice regarding slight timing shifts due to metro construction work.", ["PARENT", "STAFF"], "PUBLISHED", -11, 10),
    ("CBSE Board Exam Registration Verification", "Class 10 & 12 students and parents must verify their LOC registration particulars.", ["STUDENT", "PARENT"], "PUBLISHED", -30, -5),
    ("International Yoga Day Celebrations", "Morning assembly mass yoga demonstration on the main sports ground.", ["STUDENT", "PARENT", "TEACHER", "STAFF"], "EXPIRED", -150, -145),
    ("Independence Day Flag Hoisting Ceremony", "Detailed programme schedule for the 80th Independence Day celebrations.", ["STUDENT", "PARENT", "TEACHER", "STAFF"], "EXPIRED", -100, -95),
    ("Teacher's Day Special Assembly", "Student council organized tribute assembly for our esteemed faculty.", ["STUDENT", "TEACHER"], "EXPIRED", -80, -75),
    ("Republic Day Parade Practice Schedule", "NCC and march-past contingent rehearsal timetable.", ["STUDENT", "TEACHER"], "SCHEDULED", 10, 40),
    ("National Science Day Quiz Competition", "Upcoming inter-house science quiz competition.", ["STUDENT", "TEACHER"], "SCHEDULED", 20, 50),
    ("Guidance & Counselling Workshop on Career Options", "Special interactive session with career counsellors for senior students.", ["STUDENT", "PARENT"], "SCHEDULED", 15, 45),
    ("Cyber Safety & Responsible Social Media Usage", "Awareness seminar conducted by Ahmedabad Cyber Crime Cell.", ["STUDENT", "PARENT", "TEACHER"], "DRAFT", 5, 35),
    ("Annual School Magazine 'Abhivyakti' Article Submissions", "Inviting original poems, short stories, essays, and artwork.", ["STUDENT", "TEACHER"], "DRAFT", 12, 45),
    ("Art & Craft Summer Camp Retrospective", "Highlighting creative creations from the recent art workshop.", ["STUDENT", "PARENT"], "EXPIRED", -120, -110),
    ("Lost and Found Items Collection Desk", "Found articles at the sports complex can be claimed before month end.", ["STUDENT", "TEACHER"], "PUBLISHED", -4, 10),
    ("Student Council Investiture Ceremony", "Formal badging ceremony for newly elected school leaders and prefects.", ["STUDENT", "PARENT", "TEACHER", "STAFF"], "EXPIRED", -130, -125),
    ("Pre-Board Examination Rules & Advisory", "Advisory for Class 10 and 12 students regarding hall tickets and exam ethics.", ["STUDENT", "PARENT"], "DRAFT", 18, 50),
]

EVENTS_SPEC = [
    ("Annual Sports Day 2026", "SPORTS", "Grand annual athletics and track events meet.", -15, -15, "Main Athletics Stadium"),
    ("Science & Art Exhibition 2026", "ACADEMIC", "Interactive exhibits and working models made by students.", -8, -7, "School Exhibition Hall"),
    ("Parent-Teacher Conference (Term 2)", "PTM", "Term 2 academic review and feedback session.", 5, 5, "Classroom Blocks"),
    ("Independence Day Celebration", "CULTURAL", "Flag hoisting, patriotic cultural songs and parade.", -103, -103, "School Parade Grounds"),
    ("Republic Day Celebration 2027", "CULTURAL", "Grand republic day celebrations and honouring achievers.", 61, 61, "School Parade Grounds"),
    ("Diwali Cultural Utsav", "CULTURAL", "Rangoli competition, diya making, and traditional drama.", -20, -20, "School Auditorium"),
    ("Grand Alumni Meet 2026", "OTHER", "Annual reunion dinner and felicitation for passing batches.", 15, 15, "Campus Amphitheatre"),
    ("Annual Day & Cultural Night 2026", "CULTURAL", "Mega theatrical production and musical performance.", 25, 26, "City Performing Arts Center"),
    ("Inter-School Football Championship", "SPORTS", "Hosting 16 school teams for the prestigious championship trophy.", -35, -32, "Football Field"),
    ("Career Counselling Symposium", "ACADEMIC", "Industry leaders interact with senior secondary students.", 12, 12, "AV Presentation Hall"),
    ("Staff Welfare & Team Building Retreat", "MEETING", "Annual staff retreat and pedagogical development workshop.", -45, -44, "Nature Resort"),
    ("Gandhi Jayanti Peace Assembly", "CULTURAL", "Special prayer assembly commemorating the Father of the Nation.", -55, -55, "School Auditorium"),
    ("National Mathematics Day Quiz", "ACADEMIC", "Celebrating Srinivasa Ramanujan's birth anniversary.", 26, 26, "Maths Lab"),
    ("Environmental Awareness Walkathon", "OTHER", "Community green drive and plastic reduction campaign.", -70, -70, "City Central Boulevard"),
    ("Winter Carnival & Charity Fete", "CULTURAL", "Fun games, food stalls, and music for raising student charity funds.", 28, 28, "School Playgrounds")
]

def seed_notices_and_events(context, stdout):
    stdout.write("Seeding notices (25) and events (15)...")
    principal_user = User.objects.get(username="principal")
    Notice = apps.get_model('notices', 'Notice')
    Event = apps.get_model('events', 'Event')

    now = datetime.datetime(2026, 11, 26, 10, 0, tzinfo=datetime.timezone.utc)

    with transaction.atomic():
        # Notices
        notices_to_create = []
        for title, body, roles, status, pub_delta, exp_delta in NOTICES_SPEC:
            pub_at = now + datetime.timedelta(days=pub_delta)
            exp_at = now + datetime.timedelta(days=exp_delta) if exp_delta else None
            notices_to_create.append(Notice(
                title=title,
                body_markdown=f"### {title}\n\n{body}\n\n---\n*By Order of Principal*",
                target_roles=roles,
                publish_at=pub_at,
                expire_at=exp_at,
                status=status,
                author=principal_user
            ))
        Notice.objects.bulk_create(notices_to_create, batch_size=1000)

        # Events
        events_to_create = []
        for title, cat, desc, s_delta, e_delta, loc in EVENTS_SPEC:
            s_at = now + datetime.timedelta(days=s_delta)
            e_at = now + datetime.timedelta(days=e_delta, hours=4)
            status = 'PUBLISHED' if s_delta <= 30 else 'DRAFT'
            events_to_create.append(Event(
                title=title,
                description_markdown=f"**Event Details:** {desc}\n\nAll designated participants are requested to report on time.",
                category=cat,
                start_at=s_at,
                end_at=e_at,
                is_all_day=False,
                location=loc,
                audience_roles=["STUDENT", "PARENT", "TEACHER", "STAFF"],
                status=status,
                author=principal_user
            ))
        Event.objects.bulk_create(events_to_create, batch_size=1000)

    stdout.write(f"Notices ({len(notices_to_create)}) and Events ({len(events_to_create)}) seeded successfully.")
