from task_01_research_step import run_research
from task_02_personalised_email_drafts import create_drafts, export_submission

if __name__ == "__main__":
    run_research()
    create_drafts()
    export_submission()
    print("\\nResearch and draft tasks complete. Run task_04_mock_crm_logging.py for CRM acceptance tests.")
