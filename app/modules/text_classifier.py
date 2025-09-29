"""
Text Classification Module

This module classifies extracted resume text into different categories:
- Skills (technical skills, programming languages, tools)
- Experience (work history, job descriptions, achievements)
- Education (degrees, certifications, courses)
- Personal Information (contact details, summary)
"""

import re
import logging
from typing import Dict, List, Any, Tuple
from collections import defaultdict
import nltk
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')

from nltk.corpus import stopwords
from nltk.tokenize import sent_tokenize, word_tokenize

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ResumeTextClassifier:
    """
    Classifies resume text into structured categories using pattern matching
    and keyword-based classification.
    """
    
    def __init__(self):
        self.stop_words = set(stopwords.words('english'))
        
        # Define category keywords and patterns
        self.skill_keywords = {
            'programming_languages': [
                'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'php', 'ruby', 
                'go', 'rust', 'swift', 'kotlin', 'scala', 'r', 'matlab', 'sql', 'html', 
                'css', 'shell', 'bash', 'powershell'
            ],
            'frameworks': [
                'react', 'angular', 'vue', 'django', 'flask', 'spring', 'laravel', 
                'express', 'node.js', 'tensorflow', 'pytorch', 'keras', 'scikit-learn',
                'pandas', 'numpy', 'bootstrap', 'jquery'
            ],
            'databases': [
                'mysql', 'postgresql', 'mongodb', 'redis', 'sqlite', 'oracle',
                'sql server', 'elasticsearch', 'cassandra', 'dynamodb'
            ],
            'cloud_platforms': [
                'aws', 'azure', 'gcp', 'google cloud', 'docker', 'kubernetes',
                'jenkins', 'gitlab', 'github actions', 'terraform'
            ],
            'tools': [
                'git', 'jira', 'confluence', 'slack', 'trello', 'notion',
                'figma', 'photoshop', 'illustrator', 'excel', 'powerpoint'
            ]
        }
        
        self.experience_patterns = [
            r'(?:work\s+)?experience',
            r'employment\s+history',
            r'professional\s+experience',
            r'career\s+history',
            r'work\s+history',
            r'\d{4}\s*[-–]\s*(?:\d{4}|present)',
            r'(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{4}',
            r'(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{4}'
        ]
        
        self.education_patterns = [
            r'education',
            r'academic\s+background',
            r'qualifications',
            r'degree',
            r'bachelor',
            r'master',
            r'phd',
            r'certificate',
            r'certification',
            r'diploma',
            r'university',
            r'college',
            r'school',
            r'gpa',
            r'cgpa'
        ]
        
        self.contact_patterns = [
            r'contact\s+(?:information|details)',
            r'personal\s+(?:information|details)',
            r'phone',
            r'email',
            r'address',
            r'linkedin',
            r'github',
            r'portfolio',
            r'\+?\d{1,4}[-.\s]?\(?\d{1,3}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}',
            r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        ]
        
        # Job title indicators
        self.job_title_keywords = [
            'developer', 'engineer', 'analyst', 'manager', 'director', 'lead',
            'senior', 'junior', 'intern', 'consultant', 'specialist', 'coordinator',
            'administrator', 'architect', 'designer', 'scientist', 'researcher'
        ]
    
    def preprocess_text(self, text: str) -> str:
        """
        Clean and preprocess the text.
        
        Args:
            text (str): Raw text to preprocess
            
        Returns:
            str: Cleaned text
        """
        # Convert to lowercase
        text = text.lower()
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep important punctuation
        text = re.sub(r'[^\w\s@.-]', ' ', text)
        
        return text.strip()
    
    def extract_contact_info(self, text: str) -> Dict[str, Any]:
        """
        Extract contact information from text.
        
        Args:
            text (str): Input text
            
        Returns:
            Dict[str, Any]: Extracted contact information
        """
        contact_info = {}
        
        # Email extraction
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        if emails:
            contact_info['email'] = emails[0]
        
        # Phone number extraction
        phone_pattern = r'(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}'
        phones = re.findall(phone_pattern, text)
        if phones:
            contact_info['phone'] = phones[0]
        
        # LinkedIn extraction
        linkedin_pattern = r'linkedin\.com/in/[\w-]+'
        linkedin = re.findall(linkedin_pattern, text)
        if linkedin:
            contact_info['linkedin'] = linkedin[0]
        
        # GitHub extraction
        github_pattern = r'github\.com/[\w-]+'
        github = re.findall(github_pattern, text)
        if github:
            contact_info['github'] = github[0]
        
        return contact_info
    
    def extract_skills(self, text: str) -> Dict[str, List[str]]:
        """
        Extract and categorize skills from text.
        
        Args:
            text (str): Input text
            
        Returns:
            Dict[str, List[str]]: Categorized skills
        """
        preprocessed_text = self.preprocess_text(text)
        skills = defaultdict(list)
        
        for category, keywords in self.skill_keywords.items():
            for keyword in keywords:
                if keyword.lower() in preprocessed_text:
                    if keyword not in skills[category]:
                        skills[category].append(keyword)
        
        return dict(skills)
    
    def classify_sections(self, text: str) -> Dict[str, str]:
        """
        Classify text into different resume sections.
        
        Args:
            text (str): Input text
            
        Returns:
            Dict[str, str]: Classified sections
        """
        sentences = sent_tokenize(text)
        sections = {
            'contact': '',
            'summary': '',
            'experience': '',
            'education': '',
            'skills': '',
            'other': ''
        }
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            
            # Check for contact information
            contact_match = any(re.search(pattern, sentence_lower) for pattern in self.contact_patterns)
            if contact_match or '@' in sentence or any(char.isdigit() for char in sentence):
                sections['contact'] += sentence + ' '
                continue
            
            # Check for experience section
            exp_match = any(re.search(pattern, sentence_lower) for pattern in self.experience_patterns)
            job_title_match = any(keyword in sentence_lower for keyword in self.job_title_keywords)
            if exp_match or job_title_match:
                sections['experience'] += sentence + ' '
                continue
            
            # Check for education section
            edu_match = any(re.search(pattern, sentence_lower) for pattern in self.education_patterns)
            if edu_match:
                sections['education'] += sentence + ' '
                continue
            
            # Check for skills section
            skills_found = any(
                any(skill in sentence_lower for skill in skills_list)
                for skills_list in self.skill_keywords.values()
            )
            if skills_found or 'skill' in sentence_lower:
                sections['skills'] += sentence + ' '
                continue
            
            # Default to summary if it's at the beginning or contains summary keywords
            if len(sections['summary']) < 200 or any(word in sentence_lower for word in ['objective', 'summary', 'about']):
                sections['summary'] += sentence + ' '
            else:
                sections['other'] += sentence + ' '
        
        # Clean up sections
        for key in sections:
            sections[key] = sections[key].strip()
        
        return sections
    
    def extract_work_experience(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract structured work experience information.
        
        Args:
            text (str): Input text
            
        Returns:
            List[Dict[str, Any]]: List of work experience entries
        """
        experiences = []
        
        # Find date ranges
        date_pattern = r'(\d{4})\s*[-–]\s*(?:(\d{4})|present)'
        date_matches = re.findall(date_pattern, text, re.IGNORECASE)
        
        # Split text by potential job separators
        job_separators = r'(?=\d{4}\s*[-–])|(?=(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{4})'
        job_sections = re.split(job_separators, text, flags=re.IGNORECASE)
        
        for section in job_sections:
            if len(section.strip()) < 50:  # Skip short sections
                continue
            
            experience = {}
            
            # Extract dates
            date_match = re.search(date_pattern, section, re.IGNORECASE)
            if date_match:
                start_year = date_match.group(1)
                end_year = date_match.group(2) if date_match.group(2) else 'Present'
                experience['duration'] = f"{start_year} - {end_year}"
            
            # Extract potential job title (usually appears early in the section)
            words = section.split()
            potential_title = []
            for word in words[:15]:  # Look at first 15 words
                if any(keyword in word.lower() for keyword in self.job_title_keywords):
                    potential_title.append(word)
            
            if potential_title:
                experience['title'] = ' '.join(potential_title)
            
            experience['description'] = section.strip()
            
            if experience:
                experiences.append(experience)
        
        return experiences
    
    def analyze_resume(self, text: str) -> Dict[str, Any]:
        """
        Perform comprehensive analysis of resume text.
        
        Args:
            text (str): Resume text to analyze
            
        Returns:
            Dict[str, Any]: Comprehensive analysis results
        """
        try:
            # Extract contact information
            contact_info = self.extract_contact_info(text)
            
            # Classify sections
            sections = self.classify_sections(text)
            
            # Extract skills
            skills = self.extract_skills(text)
            
            # Extract work experience
            work_experience = self.extract_work_experience(sections.get('experience', ''))
            
            # Calculate some metrics
            total_words = len(text.split())
            total_sentences = len(sent_tokenize(text))
            
            return {
                'success': True,
                'contact_info': contact_info,
                'sections': sections,
                'skills': skills,
                'work_experience': work_experience,
                'metrics': {
                    'total_words': total_words,
                    'total_sentences': total_sentences,
                    'skills_count': sum(len(skill_list) for skill_list in skills.values()),
                    'experience_count': len(work_experience)
                }
            }
            
        except Exception as e:
            logger.error(f"Resume analysis failed: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'contact_info': {},
                'sections': {},
                'skills': {},
                'work_experience': [],
                'metrics': {}
            }


def main():
    """Test function for the text classifier."""
    classifier = ResumeTextClassifier()
    
    # Sample resume text for testing
    sample_text = """
    John Doe
    Software Engineer
    john.doe@email.com | (555) 123-4567 | linkedin.com/in/johndoe
    
    PROFESSIONAL SUMMARY
    Experienced software engineer with 5 years of experience in Python, JavaScript, and cloud technologies.
    
    TECHNICAL SKILLS
    Programming Languages: Python, JavaScript, Java, C++
    Frameworks: React, Django, Flask, Node.js
    Databases: PostgreSQL, MongoDB, Redis
    Cloud: AWS, Docker, Kubernetes
    
    WORK EXPERIENCE
    Senior Software Engineer | Tech Company | 2020 - Present
    - Developed scalable web applications using Python and React
    - Led a team of 4 developers on multiple projects
    - Implemented CI/CD pipelines using Jenkins and AWS
    
    Software Engineer | Startup Inc | 2018 - 2020
    - Built REST APIs using Django and PostgreSQL
    - Improved application performance by 40%
    
    EDUCATION
    Bachelor of Science in Computer Science | University XYZ | 2018
    GPA: 3.8/4.0
    """
    
    result = classifier.analyze_resume(sample_text)
    
    if result['success']:
        print("Analysis successful!")
        print(f"Contact Info: {result['contact_info']}")
        print(f"Skills found: {result['skills']}")
        print(f"Work Experience: {len(result['work_experience'])} positions")
        print(f"Metrics: {result['metrics']}")
    else:
        print(f"Analysis failed: {result['error']}")


if __name__ == "__main__":
    main()
