"""
sample_jobs.py
--------------
A small library of realistic job descriptions used as demo data.
In a real product, these would come from a database or a job board API.
"""

SAMPLE_JOBS = {
    "software_engineer": {
        "title": "Software Engineer (Backend)",
        "company": "TechCorp Ltd.",
        "description": """
We are looking for an experienced Software Engineer to join our backend team.

Requirements:
- 3+ years of experience with Python or Java
- Strong knowledge of REST API design and development
- Experience with relational databases (PostgreSQL, MySQL)
- Familiarity with cloud platforms (AWS, GCP, or Azure)
- Experience with Docker and Kubernetes
- Understanding of CI/CD pipelines (GitHub Actions, Jenkins)
- Proficiency in Git version control
- Strong problem-solving skills and ability to write clean, maintainable code

Nice to have:
- Experience with microservices architecture
- Knowledge of message queues (RabbitMQ, Kafka)
- Contributions to open source projects
- BSc or MSc in Computer Science or related field

Responsibilities:
- Design, develop, and maintain scalable backend services
- Write unit tests and integration tests
- Participate in code reviews
- Collaborate with frontend engineers and product managers
- Monitor and improve system performance
        """.strip()
    },

    "data_scientist": {
        "title": "Data Scientist",
        "company": "DataFlow Analytics",
        "description": """
We are hiring a Data Scientist to help us turn data into actionable insights.

Requirements:
- 2+ years of experience in data science or machine learning
- Proficiency in Python (pandas, NumPy, scikit-learn, TensorFlow or PyTorch)
- Strong understanding of statistics and probability
- Experience with SQL and data warehousing
- Ability to visualize data using Matplotlib, Seaborn, or Tableau
- Experience with NLP or computer vision is a plus
- Excellent communication skills to present findings to stakeholders

Responsibilities:
- Build and evaluate machine learning models
- Perform exploratory data analysis (EDA)
- Clean and preprocess large datasets
- Develop dashboards and reports
- Collaborate with engineering teams to deploy models to production
- Write clear documentation for your models and analyses

Education:
- BSc/MSc in Data Science, Statistics, Computer Science, or related field
        """.strip()
    },

    "marketing_manager": {
        "title": "Digital Marketing Manager",
        "company": "GrowthBrand Inc.",
        "description": """
We're looking for a creative and data-driven Digital Marketing Manager.

Requirements:
- 4+ years of digital marketing experience
- Proven track record in SEO, SEM, and content marketing
- Hands-on experience with Google Ads, Facebook Ads, and LinkedIn Ads
- Proficiency in Google Analytics and marketing automation tools (HubSpot, Marketo)
- Strong copywriting and communication skills
- Experience managing a marketing budget
- Ability to analyze campaign performance and optimize ROI

Responsibilities:
- Plan and execute multi-channel marketing campaigns
- Manage social media presence and community engagement
- Oversee email marketing campaigns and lead nurturing workflows
- Collaborate with design and content teams
- Track KPIs and present reports to leadership
- Identify trends and growth opportunities in the market

Nice to have:
- Experience with CRM software (Salesforce)
- Knowledge of HTML/CSS for email templates
- BSc in Marketing, Business, or Communications
        """.strip()
    },

    "ux_designer": {
        "title": "UX/UI Designer",
        "company": "Creative Studio",
        "description": """
We are looking for a talented UX/UI Designer who is passionate about creating
intuitive digital experiences.

Requirements:
- 2+ years of UX/UI design experience
- Proficiency in Figma, Sketch, or Adobe XD
- Strong portfolio demonstrating user-centered design
- Understanding of user research methods (interviews, usability testing, surveys)
- Knowledge of accessibility standards (WCAG)
- Ability to create wireframes, prototypes, and high-fidelity mockups
- Basic knowledge of HTML and CSS is a plus

Responsibilities:
- Conduct user research and usability testing
- Create user personas, journey maps, and wireframes
- Design responsive interfaces for web and mobile
- Collaborate closely with developers and product managers
- Iterate designs based on user feedback and data
- Maintain and evolve the design system

Education:
- BSc in Design, HCI, or related field preferred
        """.strip()
    },

    "project_manager": {
        "title": "Project Manager (IT)",
        "company": "Enterprise Solutions",
        "description": """
Seeking an experienced IT Project Manager to lead complex technology projects.

Requirements:
- 5+ years of project management experience in IT
- PMP or PRINCE2 certification preferred
- Strong knowledge of Agile and Scrum methodologies
- Experience managing cross-functional teams
- Proficiency with project management tools (Jira, Asana, MS Project)
- Excellent stakeholder management and communication skills
- Strong risk management and problem-solving abilities
- Experience with budgeting and resource planning

Responsibilities:
- Lead end-to-end delivery of IT projects (scope, schedule, budget)
- Facilitate Scrum ceremonies (sprint planning, standups, retrospectives)
- Manage vendor relationships and third-party integrations
- Produce project status reports for senior leadership
- Identify and mitigate project risks
- Ensure projects are delivered on time, within scope and budget
        """.strip()
    }
}


def get_all_jobs():
    """Return a list of job summaries (without full description) for the UI dropdown."""
    return [
        {"id": key, "title": val["title"], "company": val["company"]}
        for key, val in SAMPLE_JOBS.items()
    ]


def get_job_by_id(job_id: str) -> dict | None:
    """Fetch a single job description by its ID key."""
    return SAMPLE_JOBS.get(job_id)
