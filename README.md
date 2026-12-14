# Campus Lost & Found Management System

This Django project manages lost and found reports for a campus community.

## Features
- Student registration and login
- Report lost/found items
- Browse and search items
- Submit claims
- Admin review and claim approval
- SQLite database setup

## Workflow
1. Students register with their name, email, mobile number, department, and roll number.
2. Registered students report an item as Lost or Found, including its category, description, location, date, and an optional photo.
3. Students browse and search item reports, then submit a claim with ownership details and a contact number.
4. A submitted claim changes the item's status to **Claim Pending**. Staff review claims from the admin panel.
5. Approving a claim marks the item **Returned** and rejects other pending claims for that item. Rejecting the only pending claim makes the item **Available** again.

## Run locally
1. Create and activate a virtual environment.
2. Install dependencies:
   `pip install -r requirements.txt`
3. Apply migrations:
   `python manage.py migrate`
4. Start the server:
   `python manage.py runserver`

## Admin access
Create a staff account with Django:
`python manage.py createsuperuser`

Staff can sign in to the application to review claims in the admin panel.
