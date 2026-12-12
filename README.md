UniExit

University Graduation Clearance Portal

UniExit is a web-based university graduation clearance portal designed to simplify and streamline the graduation clearance process for final-year students and university departments.

The project aims to reduce unnecessary physical visits to campus by allowing students to interact with the clearance process online.

Technologies Used

- Python
- Django 5.2
- MySQL
- HTML
- CSS
- JavaScript

Main Project Areas

The project is organized into the following Django applications:

- Accounts: User account management.
- Academics: Academic-related information.
- Clearance: Graduation clearance processes.

Project Structure

Gradready/
├── academics/
├── accounts/
├── clearance/
├── config/
├── manage.py
├── .gitignore
└── README.md

Local Setup

1. Clone the repository

git clone https://github.com/AnyengoDavinah254/UniExit.git

2. Navigate into the project

cd Gradready

3. Create and activate a virtual environment

python -m venv venv
venv\Scripts\activate

4. Install project dependencies

pip install -r requirements.txt

5. Configure environment variables

Create a ".env" file and configure the required database credentials and Django settings.

Do not upload your ".env" file to GitHub.

6. Apply database migrations

python manage.py migrate

7. Start the development server

python manage.py runserver

Open "http://127.0.0.1:8000/" in your browser.

Project Status

GradReady is under active development.

License

To be determined.