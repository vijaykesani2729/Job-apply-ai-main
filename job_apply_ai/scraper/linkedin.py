"""
LinkedIn job scraper using Selenium and BeautifulSoup.

Provides functionality to:
- Search for job listings on LinkedIn
- Extract job details (title, company, link, description)
- Save job listings to Excel files
"""

import time
import logging
import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import undetected_chromedriver as uc
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class LinkedInScraper:
    """Scraper for LinkedIn job listings."""

    def __init__(self, headless: bool = True):
        """Initialize the LinkedIn scraper.

        Args:
            headless: Whether to run the browser in headless mode.
        """
        self.headless = headless
        self.driver = None

    def scrape_job_listings(
        self,
        keyword: str,
        location: str,
        max_jobs: int = 10
    ) -> List[Dict[str, str]]:
        """Scrape job listings from LinkedIn.

        Args:
            keyword: Job title or keyword to search for.
            location: Location to search in.
            max_jobs: Maximum number of jobs to scrape.

        Returns:
            List of dictionaries containing job details.
        """
        try:
            options = webdriver.ChromeOptions()
            if self.headless:
                options.add_argument("--headless")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument(
                "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36"
            )

            self.driver = uc.Chrome(options=options)

            # Build search URL
            search_url = (
                f"https://www.linkedin.com/jobs/search/"
                f"?keywords={keyword.replace(' ', '%20')}&"
                f"location={location.replace(' ', '%20')}"
            )

            logger.info(f"Navigating to {search_url}")
            self.driver.get(search_url)

            # Wait for job listings to load
            wait = WebDriverWait(self.driver, 15)
            wait.until(EC.presence_of_all_elements_located(
                (By.CLASS_NAME, "base-card")
            ))

            # Scroll to load more jobs
            for _ in range(3):
                self.driver.execute_script("window.scrollBy(0, 800);")
                time.sleep(2)

            # Parse job listings
            jobs = []
            job_elements = self.driver.find_elements(By.CLASS_NAME, "base-card")

            for job_element in job_elements[:max_jobs]:
                try:
                    job_data = self._extract_job_data(job_element)
                    if job_data:
                        jobs.append(job_data)
                except Exception as e:
                    logger.warning(f"Error extracting job data: {e}")
                    continue

            logger.info(f"Successfully scraped {len(jobs)} job listings")
            return jobs

        except TimeoutException:
            logger.error("Timeout waiting for job listings to load")
            return []
        except Exception as e:
            logger.error(f"Error scraping LinkedIn: {e}")
            return []
        finally:
            if self.driver:
                self.driver.quit()

    def _extract_job_data(self, job_element) -> Optional[Dict[str, str]]:
        """Extract job data from a job element.

        Args:
            job_element: Selenium WebElement representing a job listing.

        Returns:
            Dictionary with job details or None if extraction fails.
        """
        try:
            title_elem = job_element.find_element(By.CSS_SELECTOR, "h3")
            title = title_elem.text.strip()

            company_elem = job_element.find_element(By.CSS_SELECTOR, "h4")
            company = company_elem.text.strip()

            link_elem = job_element.find_element(By.TAG_NAME, "a")
            link = link_elem.get_attribute("href")

            return {
                "title": title,
                "company": company,
                "link": link,
                "source": "LinkedIn"
            }
        except NoSuchElementException as e:
            logger.debug(f"Missing job element: {e}")
            return None

    def fetch_job_description(
        self,
        job_url: str
    ) -> tuple[str, str, str]:
        """Fetch the full job description for a job posting.

        Args:
            job_url: URL of the job posting.

        Returns:
            Tuple of (title, company, description).
        """
        try:
            options = webdriver.ChromeOptions()
            if self.headless:
                options.add_argument("--headless")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")

            driver = uc.Chrome(options=options)
            driver.get(job_url)

            wait = WebDriverWait(driver, 10)
            wait.until(EC.presence_of_element_located(
                (By.CLASS_NAME, "description__text")
            ))

            # Extract title and company
            try:
                title = driver.find_element(
                    By.CSS_SELECTOR,
                    "h1.top-card-layout__title"
                ).text
            except:
                title = "Unknown"

            try:
                company = driver.find_element(
                    By.CSS_SELECTOR,
                    "a.topcard__org-name-link"
                ).text
            except:
                company = "Unknown"

            # Extract description
            description_elem = driver.find_element(
                By.CLASS_NAME,
                "description__text"
            )
            description = description_elem.text

            driver.quit()
            return title, company, description

        except Exception as e:
            logger.error(f"Error fetching job description: {e}")
            return "Unknown", "Unknown", ""

    def save_jobs_to_excel(
        self,
        jobs: List[Dict[str, str]],
        output_path: str
    ) -> None:
        """Save job listings to an Excel file.

        Args:
            jobs: List of job dictionaries.
            output_path: Path to save the Excel file.
        """
        try:
            df = pd.DataFrame(jobs)
            df.to_excel(output_path, index=False, engine="openpyxl")
            logger.info(f"Saved {len(jobs)} jobs to {output_path}")
        except Exception as e:
            logger.error(f"Error saving jobs to Excel: {e}")
            raise
