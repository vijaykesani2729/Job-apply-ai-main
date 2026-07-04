#!/usr/bin/env python3
"""
Command-line interface for Job Application AI Agent.

Provides commands for:
- web: Start the web interface
- scrape: Scrape job listings from LinkedIn
- batch: Generate tailored CVs for multiple jobs
- tailor: Generate a tailored CV for a single job
"""

import argparse
import sys
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="Job Application AI Agent - Automate your job applications",
        prog="job-apply-ai"
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Web command
    web_parser = subparsers.add_parser("web", help="Start the web interface")
    web_parser.add_argument(
        "--host",
        default="localhost",
        help="Host to bind to (default: localhost)"
    )
    web_parser.add_argument(
        "--port",
        type=int,
        default=5000,
        help="Port to bind to (default: 5000)"
    )
    web_parser.add_argument(
        "--debug",
        action="store_true",
        help="Run in debug mode"
    )

    # Scrape command
    scrape_parser = subparsers.add_parser("scrape", help="Scrape job listings")
    scrape_parser.add_argument(
        "--keyword",
        required=True,
        help="Job title or keyword to search for"
    )
    scrape_parser.add_argument(
        "--location",
        default="Remote",
        help="Location to search in (default: Remote)"
    )
    scrape_parser.add_argument(
        "--max-jobs",
        type=int,
        default=10,
        help="Maximum number of jobs to scrape (default: 10)"
    )
    scrape_parser.add_argument(
        "--output-file",
        help="Path to save the jobs Excel file"
    )

    # Batch command
    batch_parser = subparsers.add_parser(
        "batch",
        help="Generate tailored CVs for multiple jobs"
    )
    batch_parser.add_argument(
        "--cv",
        required=True,
        help="Path to CV template (.docx)"
    )
    batch_parser.add_argument(
        "--jobs-file",
        required=True,
        help="Path to jobs Excel file"
    )
    batch_parser.add_argument(
        "--output-dir",
        help="Directory to save tailored CVs"
    )

    # Tailor command
    tailor_parser = subparsers.add_parser(
        "tailor",
        help="Generate a tailored CV for a single job"
    )
    tailor_parser.add_argument(
        "--cv",
        required=True,
        help="Path to CV template (.docx)"
    )
    tailor_parser.add_argument(
        "--job",
        required=True,
        help="Path to job description file (.txt)"
    )
    tailor_parser.add_argument(
        "--output",
        help="Path to save the tailored CV"
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    try:
        if args.command == "web":
            return cmd_web(args)
        elif args.command == "scrape":
            return cmd_scrape(args)
        elif args.command == "batch":
            return cmd_batch(args)
        elif args.command == "tailor":
            return cmd_tailor(args)
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        return 1

    return 0


def cmd_web(args):
    """Start the web interface."""
    try:
        from job_apply_ai.ui.app import create_app
        app = create_app()
        logger.info(f"Starting web interface on http://{args.host}:{args.port}")
        app.run(host=args.host, port=args.port, debug=args.debug)
        return 0
    except Exception as e:
        logger.error(f"Failed to start web interface: {e}")
        return 1


def cmd_scrape(args):
    """Scrape job listings."""
    try:
        from job_apply_ai.scraper.linkedin import LinkedInScraper
        from job_apply_ai.utils.helpers import ensure_directory_exists
        from datetime import datetime

        logger.info(f"Scraping jobs for '{args.keyword}' in '{args.location}'...")

        scraper = LinkedInScraper(headless=True)
        jobs = scraper.scrape_job_listings(
            args.keyword,
            args.location,
            max_jobs=args.max_jobs
        )

        if not jobs:
            logger.warning("No jobs found.")
            return 1

        logger.info(f"Found {len(jobs)} jobs")

        # Determine output file
        if args.output_file:
            output_file = args.output_file
        else:
            output_dir = Path.cwd() / "job_apply_ai" / "outputs" / "jobs"
            ensure_directory_exists(str(output_dir))
            today = datetime.today().strftime("%Y-%m-%d")
            output_file = output_dir / f"linkedin_jobs_{today}.xlsx"

        scraper.save_jobs_to_excel(jobs, str(output_file))
        logger.info(f"Jobs saved to {output_file}")
        return 0
    except Exception as e:
        logger.error(f"Failed to scrape jobs: {e}")
        return 1


def cmd_batch(args):
    """Generate tailored CVs for multiple jobs."""
    try:
        from job_apply_ai.cv_modifier.cv_analyzer import batch_process_jobs
        from job_apply_ai.utils.helpers import ensure_directory_exists
        from pathlib import Path

        if not Path(args.cv).exists():
            logger.error(f"CV template not found: {args.cv}")
            return 1

        if not Path(args.jobs_file).exists():
            logger.error(f"Jobs file not found: {args.jobs_file}")
            return 1

        output_dir = args.output_dir or str(
            Path.cwd() / "job_apply_ai" / "outputs" / "cvs"
        )
        ensure_directory_exists(output_dir)

        logger.info("Generating tailored CVs...")
        generated_cvs = batch_process_jobs(args.jobs_file, args.cv, output_dir)

        if generated_cvs:
            logger.info(f"Generated {len(generated_cvs)} tailored CVs")
            for cv_path in generated_cvs:
                logger.info(f"  - {cv_path}")
            return 0
        else:
            logger.warning("Failed to generate any CVs")
            return 1
    except Exception as e:
        logger.error(f"Failed to batch process CVs: {e}")
        return 1


def cmd_tailor(args):
    """Generate a tailored CV for a single job."""
    try:
        from job_apply_ai.cv_modifier.cv_analyzer import CVAnalyzer
        from pathlib import Path

        if not Path(args.cv).exists():
            logger.error(f"CV template not found: {args.cv}")
            return 1

        if not Path(args.job).exists():
            logger.error(f"Job description file not found: {args.job}")
            return 1

        # Read job description
        with open(args.job, "r", encoding="utf-8") as f:
            job_description = f.read()

        logger.info("Analyzing job and tailoring CV...")
        analyzer = CVAnalyzer()
        output_path = analyzer.tailor_single_cv(
            cv_template_path=args.cv,
            job_description=job_description,
            output_path=args.output
        )

        logger.info(f"Tailored CV saved to {output_path}")
        return 0
    except Exception as e:
        logger.error(f"Failed to tailor CV: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
