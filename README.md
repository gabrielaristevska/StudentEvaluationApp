## About the App
A full-featured web application designed for academic environments, where professors can create and manage quizzes, and students can take them, track their progress, and receive personalized feedback. The platform supports bulk question uploads via Excel files and visualizes performance using graphs for deeper insights.
## Prerequisites
Before you begin, make sure you have:
* Python 3.10+ installed on your system
* An IDE or code editor for Python development (e.g., VS Code, PyCharm, Sublime Text)
* Git (optional, for cloning the repository)

## Setup
1. Clone the repository

    `git clone https://github.com/gabrielaristevska/StudentEvaluationApp.git`

    `cd StudentEvaluationApp`


2. Create and activate a virtual environment

   `python -m venv venv`

   `source venv/bin/activate  # On Windows: venv\Scripts\activate`


3. Install dependencies

   `pip install -r requirements.txt`


4. Set up environment variables (Create a .env file in the project root)

   `API_KEY=your_api_key_here`


5. Apply migrations

   `python manage.py migrate`


6. Create a superuser

   `python manage.py createsuperuser`


7. Run the development server

   `python manage.py runserver`

