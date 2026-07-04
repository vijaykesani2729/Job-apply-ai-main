"""
CV analyzer and tailor using spaCy NLP and OpenAI API.

Provides functionality to:
- Analyze job descriptions to extract key skills and requirements
- Extract skills from CV documents
- Tailor CV content to match job requirements
- Generate multiple tailored CVs for batch processing
"""

import logging
import os
import re
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

import pandas as pd
import spacy
from docx import Document
from docx.shared import Pt, RGBColor
import openai

logger = logging.getLogger(__name__)


class CVAnalyzer:
    """Analyze and tailor CVs based on job descriptions."""

    def __init__(self):
        """Initialize the CV analyzer with spaCy and OpenAI."""
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            logger.warning(
                "spaCy model not found. Installing en_core_web_sm..."
            )
            os.system("python -m spacy download en_core_web_sm")
            self.nlp = spacy.load("en_core_web_sm")

        # Initialize OpenAI
        self.api_key = os.getenv("OPENAI_API_KEY")
        if self.api_key:
            openai.api_key = self.api_key

        self.skills_keywords = {
            "Python",
            "JavaScript",
            "Java",
            "C++",
            "SQL",
            "Django",
            "Flask",
            "React",
            "Node.js",
            "AWS",
            "Docker",
            "Kubernetes",
            "Git",
            "Agile",
            "Machine Learning",
            "Deep Learning",
        }

    def extract_skills_from_text(self, text: str) -> List[str]:
        """Extract skills from text using spaCy and keyword matching.

        Args:
            text: Text to analyze (job description or CV).

        Returns:
            List of extracted skills.
        """
        skills = []
        text_lower = text.lower()

        # Keyword-based matching
        for skill in self.skills_keywords:
            if skill.lower() in text_lower:
                skills.append(skill)

        # NER-based extraction
        doc = self.nlp(text)
        for ent in doc.ents:
            if ent.label_ in ["ORG", "PRODUCT"]:
                if len(ent.text) > 2:  # Filter out very short matches
                    skills.append(ent.text)

        return list(set(skills))  # Remove duplicates

    def extract_cv_content(self, cv_path: str) -> Dict[str, str]:
        """Extract content from a CV document.

        Args:
            cv_path: Path to the CV file (.docx).

        Returns:
            Dictionary with sections and their content.
        """
        try:
            doc = Document(cv_path)
            content = {
                "sections": {},
                "full_text": "",
                "skills_section": ""
            }

            current_section = None
            for para in doc.paragraphs:
                text = para.text.strip()
                if not text:
                    continue

                content["full_text"] += text + "\n"

                # Detect section headers
                if self._is_section_header(text):
                    current_section = text.lower()
                    content["sections"][current_section] = ""
                    if "skill" in current_section:
                        content["skills_section"] = current_section
                elif current_section:
                    content["sections"][current_section] += text + "\n"

            return content
        except Exception as e:
            logger.error(f"Error extracting CV content: {e}")
            return {"sections": {}, "full_text": "", "skills_section": ""}

    def _is_section_header(self, text: str) -> bool:
        """Check if text is a section header.

        Args:
            text: Text to check.

        Returns:
            True if text appears to be a section header.
        """
        common_headers = {
            "skills",
            "technical skills",
            "core competencies",
            "expertise",
            "experience",
            "education",
            "summary",
            "about",
        }
        return text.lower() in common_headers or len(text.split()) <= 3

    def tailor_cv(
        self,
        cv_content: Dict[str, str],
        job_description: str,
        company_name: str,
        job_title: str
    ) -> Dict[str, str]:
        """Tailor CV content to match job description.

        Args:
            cv_content: Extracted CV content.
            job_description: Full job description.
            company_name: Name of the company.
            job_title: Job title.

        Returns:
            Dictionary with tailored CV content.
        """
        try:
            # Extract skills from job description
            job_skills = self.extract_skills_from_text(job_description)
            cv_text = cv_content.get("full_text", "")

            if not job_skills:
                logger.warning("No skills extracted from job description")
                return cv_content

            # Use OpenAI to tailor if API key is available
            if self.api_key:
                return self._tailor_with_ai(
                    cv_content,
                    job_description,
                    job_skills,
                    company_name,
                    job_title
                )
            else:
                return self._tailor_with_matching(
                    cv_content,
                    job_skills
                )

        except Exception as e:
            logger.error(f"Error tailoring CV: {e}")
            return cv_content

    def _tailor_with_matching(
        self,
        cv_content: Dict[str, str],
        job_skills: List[str]
    ) -> Dict[str, str]:
        """Tailor CV using keyword matching.

        Args:
            cv_content: Extracted CV content.
            job_skills: List of skills from job description.

        Returns:
            Tailored CV content.
        """
        tailored = cv_content.copy()
        cv_skills = self.extract_skills_from_text(
            cv_content.get("full_text", "")
        )

        # Find matching skills
        matching_skills = set(cv_skills) & set(job_skills)
        if matching_skills:
            tailored["matched_skills"] = list(matching_skills)
        else:
            tailored["matched_skills"] = []

        return tailored

    def _tailor_with_ai(
        self,
        cv_content: Dict[str, str],
        job_description: str,
        job_skills: List[str],
        company_name: str,
        job_title: str
    ) -> Dict[str, str]:
        """Tailor CV using OpenAI API.

        Args:
            cv_content: Extracted CV content.
            job_description: Full job description.
            job_skills: List of skills from job description.
            company_name: Name of the company.
            job_title: Job title.

        Returns:
            Tailored CV content.
        """
        try:
            prompt = f"""
            Based on the following job description for {job_title} at {company_name},
            suggest how to tailor the CV to highlight relevant skills.

            Job Description:
            {job_description}

            Required Skills: {', '.join(job_skills)}

            CV Content:
            {cv_content.get('full_text', '')}

            Please suggest specific modifications to emphasize relevant skills
            and experience for this job.
            """

            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system",
                     "content": "You are a professional CV advisor."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.7
            )

            tailored = cv_content.copy()
            tailored["ai_suggestions"] = response["choices"][0]["message"]["content"]
            tailored["matched_skills"] = job_skills

            return tailored

        except Exception as e:
            logger.error(f"Error using OpenAI API: {e}")
            return self._tailor_with_matching(cv_content, job_skills)

    def create_tailored_cv(
        self,
        cv_path: str,
        tailored_content: Dict[str, str],
        company_name: str,
        job_title: str,
        output_path: Optional[str] = None
    ) -> str:
        """Create a tailored CV document.

        Args:
            cv_path: Path to the original CV template.
            tailored_content: Tailored content from tailor_cv.
            company_name: Name of the company.
            job_title: Job title.
            output_path: Path to save the tailored CV.

        Returns:
            Path to the created CV file.
        """
        try:
            # Load original CV
            doc = Document(cv_path)

            # Update skills section if matched skills available
            if tailored_content.get("matched_skills"):
                for para in doc.paragraphs:
                    if "skill" in para.text.lower():
                        # Add matched skills
                        for skill in tailored_content["matched_skills"]:
                            new_para = para.insert_paragraph_before(f"• {skill}")
                            break

            # Generate output filename
            if not output_path:
                today = datetime.today().strftime("%Y-%m-%d")
                clean_company = re.sub(r"[^a-zA-Z0-9]", "_", company_name)
                clean_job = re.sub(r"[^a-zA-Z0-9]", "_", job_title)
                filename = f"CV_{today}_{clean_company}_{clean_job}.docx"
                output_path = filename

            doc.save(output_path)
            logger.info(f"Tailored CV saved to {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Error creating tailored CV: {e}")
            raise

    def tailor_single_cv(
        self,
        cv_template_path: str,
        job_description: str,
        output_path: Optional[str] = None
    ) -> str:
        """Tailor a single CV for a given job description.

        Args:
            cv_template_path: Path to CV template.
            job_description: Job description text.
            output_path: Path to save the tailored CV.

        Returns:
            Path to the tailored CV.
        """
        try:
            # Extract CV content
            cv_content = self.extract_cv_content(cv_template_path)

            # Tailor CV
            tailored = self.tailor_cv(
                cv_content,
                job_description,
                company_name="Company",
                job_title="Job Title"
            )

            # Create tailored CV
            if not output_path:
                output_path = f"CV_tailored_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"

            return self.create_tailored_cv(
                cv_template_path,
                tailored,
                "Company",
                "Job Title",
                output_path
            )

        except Exception as e:
            logger.error(f"Error tailoring single CV: {e}")
            raise


def batch_process_jobs(
    jobs_excel_path: str,
    cv_template_path: str,
    output_dir: str
) -> List[str]:
    """Generate tailored CVs for multiple jobs in batch.

    Args:
        jobs_excel_path: Path to Excel file with job listings.
        cv_template_path: Path to CV template.
        output_dir: Directory to save tailored CVs.

    Returns:
        List of paths to generated CV files.
    """
    try:
        # Read jobs from Excel
        df = pd.read_excel(jobs_excel_path)
        analyzer = CVAnalyzer()
        generated_cvs = []

        for idx, row in df.iterrows():
            try:
                company = row.get("company", "Unknown")
                title = row.get("title", "Unknown")
                description = row.get("description", "")

                if not description:
                    logger.warning(
                        f"No description for {title} at {company}, skipping..."
                    )
                    continue

                logger.info(
                    f"Processing job {idx + 1}/{len(df)}: {title} at {company}"
                )

                # Extract CV content
                cv_content = analyzer.extract_cv_content(cv_template_path)

                # Tailor CV
                tailored = analyzer.tailor_cv(
                    cv_content,
                    description,
                    company,
                    title
                )

                # Create tailored CV
                output_path = Path(output_dir) / f"CV_{idx}_{company}_{title}.docx"
                cv_path = analyzer.create_tailored_cv(
                    cv_template_path,
                    tailored,
                    company,
                    title,
                    str(output_path)
                )

                generated_cvs.append(cv_path)

            except Exception as e:
                logger.error(
                    f"Error processing job {title} at {company}: {e}"
                )
                continue

        logger.info(
            f"Batch processing complete. Generated {len(generated_cvs)} CVs"
        )
        return generated_cvs

    except Exception as e:
        logger.error(f"Error in batch processing: {e}")
        return []
