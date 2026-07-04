"""
Job Application AI Agent - Automated job application customization tool.

This package provides tools for scraping job listings, analyzing job descriptions,
and automatically tailoring CVs to match job requirements.
"""

__version__ = "0.1.0"
__author__ = "Job Apply AI Team"
__license__ = "MIT"

from job_apply_ai.scraper.linkedin import LinkedInScraper
from job_apply_ai.cv_modifier.cv_analyzer import CVAnalyzer

__all__ = [
    "LinkedInScraper",
    "CVAnalyzer",
]
