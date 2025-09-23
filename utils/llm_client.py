"""
LLM Client for Resume ATS Analysis using NVIDIA Nemotron
"""

import json
import re
import os
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Get configuration from environment variables
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
NVIDIA_BASE_URL = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "nvidia/llama-3.3-nemotron-super-49b-v1.5")

# Validate API key
if not NVIDIA_API_KEY:
    raise ValueError("NVIDIA_API_KEY environment variable is required. Please set it in your .env file or environment.")

# Initialize NVIDIA API client
client = OpenAI(
    base_url=NVIDIA_BASE_URL,
    api_key=NVIDIA_API_KEY
)

def analyze_resume(resume_text: str, job_description: str) -> dict:
    """
    Analyze resume against job description using NVIDIA Nemotron LLM
    
    Args:
        resume_text (str): Extracted text from resume
        job_description (str): Job description text
    
    Returns:
        dict: Analysis results containing ATS score, keywords, and suggestions
    """
    
    # Enhanced prompt with detailed scoring criteria
    prompt = f"""You are an expert ATS (Applicant Tracking System) evaluator. Analyze this resume against the job description and provide a comprehensive assessment.

RESUME TEXT:
{resume_text[:3000]}

JOB DESCRIPTION:
{job_description[:1500]}

PROVIDE ANALYSIS IN THIS EXACT JSON FORMAT (no other text, no thinking, just JSON):
{{
    "ats_score": 75,
    "score_summary": "Brief 1-2 sentence assessment of overall competitiveness",
    "matched_keywords": ["exact keyword matches found in resume"],
    "missing_keywords": ["critical keywords from job description missing in resume"],
    "score_breakdown": {{
        "keywords": 18,
        "experience": 20,
        "skills": 16,
        "education": 12,
        "formatting": 14
    }},
    "detailed_analysis": {{
        "strengths": ["specific resume strengths"],
        "weaknesses": ["specific areas needing improvement"],
        "keyword_analysis": "Detailed analysis of keyword matching and gaps",
        "experience_assessment": "Assessment of work experience relevance and presentation",
        "skills_gap_analysis": "Analysis of skills alignment with job requirements"
    }},
    "text_replacements": [
        {{
            "section": "Experience",
            "original_text": "brief excerpt from resume",
            "improved_text": "improved version with action verbs and metrics",
            "reason": "explanation of why this improvement helps ATS"
        }}
    ],
    "detailed_suggestions": [
        {{
            "priority": "High",
            "category": "Keywords",
            "issue": "specific issue identified",
            "solution": "actionable solution",
            "expected_impact": "expected ATS score improvement"
        }}
    ],
    "score_explanation": "Detailed explanation of how each category was scored with specific reasoning",
    "next_steps": "1. First priority action. 2. Second priority action. 3. Third priority action."
}}

SCORING CRITERIA:

KEYWORDS (0-25 points):
- Exact matches of job requirements: 15-25 points
- Partial matches or synonyms: 8-14 points  
- Few/no matches: 0-7 points

EXPERIENCE (0-25 points):
- Highly relevant experience with quantified achievements: 20-25 points
- Relevant experience, some quantification: 15-19 points
- Some relevant experience, limited quantification: 8-14 points
- Limited relevant experience: 0-7 points

SKILLS (0-20 points):
- Strong match with required technical/soft skills: 16-20 points
- Good match with most required skills: 12-15 points
- Partial match with some skills: 6-11 points
- Limited skill alignment: 0-5 points

EDUCATION (0-15 points):
- Perfect match for education requirements: 12-15 points
- Good match or exceeds requirements: 8-11 points
- Meets minimum requirements: 4-7 points
- Below requirements: 0-3 points

FORMATTING (0-15 points):
- ATS-friendly format, clear sections, consistent formatting: 12-15 points
- Good structure, minor formatting issues: 8-11 points
- Some structure, formatting problems: 4-7 points
- Poor formatting, hard to parse: 0-3 points

Return ONLY the JSON object."""

    try:
        # Make API call to NVIDIA Nemotron
        completion = client.chat.completions.create(
            model=NVIDIA_MODEL,
            messages=[
                {"role": "system", "content": "You are an expert ATS resume evaluator. You MUST respond with ONLY valid JSON. Do not include any explanations, thinking, or other text. Start with { and end with }."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,  # Very low temperature for consistent analysis
            top_p=0.8,
            max_tokens=4096,
            frequency_penalty=0,
            presence_penalty=0,
            stream=False
        )
        
        # Extract and clean response
        response_content = completion.choices[0].message.content.strip()
        
        # Clean response content - remove thinking tags and markdown formatting
        if '<think>' in response_content:
            think_end = response_content.find('</think>')
            if think_end != -1:
                response_content = response_content[think_end + 8:].strip()
        
        # Remove markdown formatting
        if response_content.startswith('```json'):
            response_content = response_content[7:]
        if response_content.startswith('```'):
            response_content = response_content[3:]
        if response_content.endswith('```'):
            response_content = response_content[:-3]
        response_content = response_content.strip()
        
        # Extract JSON object if there's extra text
        json_start = response_content.find('{')
        json_end = response_content.rfind('}')
        if json_start != -1 and json_end != -1 and json_end > json_start:
            response_content = response_content[json_start:json_end + 1]
        
        # Parse and validate JSON response
        try:
            result = json.loads(response_content)
            
            # Validate and enhance the result
            validated_result = validate_and_enhance_result(result, resume_text, job_description)
            
            return validated_result
            
        except json.JSONDecodeError as e:
            # If JSON parsing fails, use fallback analysis
            return create_fallback_analysis(resume_text, job_description, response_content)
    
    except Exception as e:
        # Return enhanced fallback analysis on API failure
        return create_enhanced_fallback_analysis(resume_text, job_description)

def validate_and_enhance_result(result: dict, resume_text: str, job_description: str) -> dict:
    """
    Validate and enhance the LLM result with additional checks
    
    Args:
        result (dict): Raw LLM result
        resume_text (str): Original resume text
        job_description (str): Original job description
    
    Returns:
        dict: Validated and enhanced result
    """
    
    # Ensure required fields exist with defaults
    validated_result = {
        'ats_score': max(0, min(100, int(result.get('ats_score', 50)))),
        'score_summary': result.get('score_summary', 'Analysis completed'),
        'matched_keywords': result.get('matched_keywords', [])[:20],  # Limit to 20
        'missing_keywords': result.get('missing_keywords', [])[:20],  # Limit to 20
        'text_replacements': result.get('text_replacements', [])[:10],
        'detailed_suggestions': result.get('detailed_suggestions', [])[:15],
        'score_breakdown': result.get('score_breakdown', {}),
        'detailed_analysis': result.get('detailed_analysis', {}),
        'score_explanation': result.get('score_explanation', 'Score analysis completed.'),
        'next_steps': result.get('next_steps', 'Review and improve based on suggestions.'),
        
        # Legacy compatibility fields
        'suggestions': [],
        'feedback': result.get('score_explanation', 'Analysis completed successfully.')
    }
    
    # Validate score breakdown
    breakdown = validated_result['score_breakdown']
    if not breakdown or not isinstance(breakdown, dict):
        # Create default breakdown based on total score
        total_score = validated_result['ats_score']
        validated_result['score_breakdown'] = {
            'keywords': min(25, max(0, int(total_score * 0.25))),
            'experience': min(25, max(0, int(total_score * 0.25))),
            'skills': min(20, max(0, int(total_score * 0.20))),
            'education': min(15, max(0, int(total_score * 0.15))),
            'formatting': min(15, max(0, int(total_score * 0.15)))
        }
    else:
        # Validate existing breakdown
        for category, max_score in [('keywords', 25), ('experience', 25), ('skills', 20), ('education', 15), ('formatting', 15)]:
            if category not in breakdown:
                breakdown[category] = int(validated_result['ats_score'] * (max_score / 100))
            else:
                breakdown[category] = max(0, min(max_score, int(breakdown[category])))
    
    # Generate legacy suggestions from detailed_suggestions
    suggestions = []
    for item in validated_result['detailed_suggestions']:
        if isinstance(item, dict):
            category = item.get('category', 'General')
            solution = item.get('solution', item.get('issue', str(item)))
            suggestions.append(f"{category}: {solution}")
        else:
            suggestions.append(str(item))
    validated_result['suggestions'] = suggestions
    
    # Validate detailed_analysis structure
    analysis = validated_result['detailed_analysis']
    if not isinstance(analysis, dict):
        validated_result['detailed_analysis'] = {
            'strengths': ['Resume processed successfully'],
            'weaknesses': ['Areas for improvement identified'],
            'keyword_analysis': 'Keyword analysis completed',
            'experience_assessment': 'Experience assessment completed',
            'skills_gap_analysis': 'Skills analysis completed'
        }
    
    return validated_result

def parse_fallback_response(response_text: str) -> dict:
    """
    Fallback parser for non-JSON responses
    
    Args:
        response_text (str): Raw response text from LLM
    
    Returns:
        dict: Parsed analysis results
    """
    
    # Try to extract ATS score
    score_match = re.search(r'(?:ats_score|score).*?(\d+)', response_text, re.IGNORECASE)
    ats_score = int(score_match.group(1)) if score_match else 50
    
    # Extract keywords (simple approach)
    matched_keywords = []
    missing_keywords = []
    suggestions = []
    
    # Look for common patterns
    lines = response_text.split('\n')
    current_section = None
    
    for line in lines:
        line = line.strip()
        if 'matched' in line.lower() and 'keyword' in line.lower():
            current_section = 'matched'
        elif 'missing' in line.lower() and 'keyword' in line.lower():
            current_section = 'missing'
        elif 'suggestion' in line.lower() or 'recommend' in line.lower():
            current_section = 'suggestions'
        elif line.startswith('•') or line.startswith('-') or line.startswith('*'):
            item = line[1:].strip()
            if current_section == 'matched' and len(matched_keywords) < 10:
                matched_keywords.append(item)
            elif current_section == 'missing' and len(missing_keywords) < 10:
                missing_keywords.append(item)
            elif current_section == 'suggestions' and len(suggestions) < 8:
                suggestions.append(item)
    
    return {
        'ats_score': min(100, max(0, ats_score)),
        'matched_keywords': matched_keywords,
        'missing_keywords': missing_keywords,
        'suggestions': suggestions if suggestions else ["Consider adding more relevant keywords from the job description"],
        'feedback': "Analysis completed with fallback parsing. Results may be limited."
    }

def create_fallback_analysis(resume_text: str, job_description: str, response_content: str = "") -> dict:
    """
    Create fallback analysis when JSON parsing fails
    
    Args:
        resume_text (str): Original resume text
        job_description (str): Original job description  
        response_content (str): Raw LLM response
    
    Returns:
        dict: Fallback analysis results
    """
    
    # Try to extract information from raw response
    parsed_data = parse_fallback_response(response_content) if response_content else {}
    
    # Basic keyword analysis
    resume_lower = resume_text.lower()
    job_lower = job_description.lower()
    
    # Extract potential keywords from job description
    job_keywords = extract_keywords_from_text(job_description)
    matched_keywords = [kw for kw in job_keywords if kw.lower() in resume_lower]
    missing_keywords = [kw for kw in job_keywords if kw.lower() not in resume_lower][:10]
    
    # Calculate basic score
    keyword_match_ratio = len(matched_keywords) / max(1, len(job_keywords))
    base_score = int(keyword_match_ratio * 60) + 25  # Base score between 25-85
    
    return {
        'ats_score': max(30, min(85, parsed_data.get('ats_score', base_score))),
        'score_summary': parsed_data.get('score_summary', 'Analysis completed with basic keyword matching'),
        'matched_keywords': matched_keywords[:15],
        'missing_keywords': missing_keywords,
        'text_replacements': parsed_data.get('text_replacements', []),
        'detailed_suggestions': parsed_data.get('detailed_suggestions', [
            {
                'priority': 'High',
                'category': 'Keywords',
                'issue': 'Limited keyword analysis available',
                'solution': 'Review job description and add missing relevant keywords',
                'expected_impact': 'Improve keyword matching score'
            }
        ]),
        'score_breakdown': {
            'keywords': int(base_score * 0.25),
            'experience': int(base_score * 0.25),
            'skills': int(base_score * 0.20),
            'education': int(base_score * 0.15),
            'formatting': int(base_score * 0.15)
        },
        'detailed_analysis': {
            'strengths': ['Resume content processed'],
            'weaknesses': ['Detailed analysis limited due to parsing issues'],
            'keyword_analysis': f'Found {len(matched_keywords)} matching keywords out of {len(job_keywords)} identified',
            'experience_assessment': 'Experience assessment requires manual review',
            'skills_gap_analysis': 'Skills gap analysis requires manual review'
        },
        'score_explanation': f'Fallback scoring based on keyword matching: {len(matched_keywords)}/{len(job_keywords)} keywords found',
        'next_steps': '1. Review and add missing keywords. 2. Enhance experience descriptions. 3. Improve overall formatting.',
        'suggestions': parsed_data.get('suggestions', ['Add more relevant keywords', 'Quantify achievements', 'Improve formatting']),
        'feedback': 'Analysis completed with fallback method due to parsing issues.'
    }

def create_enhanced_fallback_analysis(resume_text: str, job_description: str) -> dict:
    """
    Create enhanced fallback analysis on API failure
    
    Args:
        resume_text (str): Original resume text
        job_description (str): Original job description
    
    Returns:
        dict: Enhanced fallback analysis results
    """
    
    # Enhanced keyword and content analysis
    resume_lower = resume_text.lower()
    job_lower = job_description.lower()
    
    # Extract keywords and analyze content
    job_keywords = extract_keywords_from_text(job_description)
    matched_keywords = []
    missing_keywords = []
    
    for keyword in job_keywords:
        if keyword.lower() in resume_lower:
            matched_keywords.append(keyword)
        else:
            missing_keywords.append(keyword)
    
    # Content analysis
    has_experience = any(term in resume_lower for term in ['experience', 'work', 'employment', 'position', 'role'])
    has_education = any(term in resume_lower for term in ['education', 'degree', 'university', 'college', 'school'])
    has_skills = any(term in resume_lower for term in ['skills', 'technologies', 'programming', 'proficient'])
    has_contact = any(term in resume_text for term in ['@', 'email', 'phone'])
    
    # Calculate score based on content analysis
    keyword_score = min(25, len(matched_keywords) * 2)
    experience_score = 20 if has_experience else 10
    education_score = 12 if has_education else 6
    skills_score = 16 if has_skills else 8
    formatting_score = 12 if has_contact else 6
    
    total_score = keyword_score + experience_score + education_score + skills_score + formatting_score
    
    return {
        'ats_score': total_score,
        'score_summary': f'Enhanced analysis completed - {"Strong" if total_score >= 70 else "Good" if total_score >= 50 else "Needs improvement"} candidate profile',
        'matched_keywords': matched_keywords[:15],
        'missing_keywords': missing_keywords[:15],
        'text_replacements': [
            {
                'section': 'General',
                'original_text': 'Standard resume content',
                'improved_text': 'Enhanced content with action verbs and quantified achievements',
                'reason': 'Improves ATS parsing and recruiter engagement'
            }
        ],
        'detailed_suggestions': [
            {
                'priority': 'High',
                'category': 'Keywords',
                'issue': f'Missing {len(missing_keywords)} relevant keywords',
                'solution': 'Incorporate missing keywords naturally into experience and skills sections',
                'expected_impact': f'Could improve score by {min(20, len(missing_keywords) * 2)} points'
            },
            {
                'priority': 'Medium',
                'category': 'Content',
                'issue': 'Content structure could be enhanced',
                'solution': 'Add quantified achievements and action verbs to descriptions',
                'expected_impact': 'Improve overall presentation and ATS compatibility'
            }
        ],
        'score_breakdown': {
            'keywords': keyword_score,
            'experience': experience_score,
            'skills': skills_score,
            'education': education_score,
            'formatting': formatting_score
        },
        'detailed_analysis': {
            'strengths': [f'Found {len(matched_keywords)} relevant keywords'] + 
                        (['Has experience section' if has_experience else 'Missing experience section']) +
                        (['Has education section' if has_education else 'Missing education section']) +
                        (['Has skills section' if has_skills else 'Missing skills section']),
            'weaknesses': ['Enhanced analysis limited without AI processing'] + 
                         (['Missing experience details' if not has_experience else '']) +
                         (['Missing education details' if not has_education else '']) +
                         (['Missing skills details' if not has_skills else '']),
            'keyword_analysis': f'Matched {len(matched_keywords)} of {len(job_keywords)} identified keywords. Focus on incorporating missing keywords.',
            'experience_assessment': 'Experience section detected' if has_experience else 'Experience section needs to be added or enhanced',
            'skills_gap_analysis': f'Skills analysis shows {"good alignment" if has_skills else "need for skills section enhancement"}'
        },
        'score_explanation': f'Keywords: {keyword_score}/25, Experience: {experience_score}/25, Skills: {skills_score}/20, Education: {education_score}/15, Formatting: {formatting_score}/15',
        'next_steps': '1. Add missing keywords from job description. 2. Quantify achievements with specific metrics. 3. Enhance formatting and structure.',
        'suggestions': ['Add missing keywords', 'Quantify achievements', 'Improve formatting', 'Enhance content structure'],
        'feedback': 'Enhanced fallback analysis completed successfully.'
    }

def extract_keywords_from_text(text: str) -> list:
    """
    Extract potential keywords from job description text
    
    Args:
        text (str): Text to extract keywords from
    
    Returns:
        list: List of extracted keywords
    """
    
    # Common tech keywords and skills to look for
    tech_keywords = [
        'Python', 'Java', 'JavaScript', 'React', 'Node.js', 'Angular', 'Vue.js',
        'SQL', 'MongoDB', 'PostgreSQL', 'MySQL', 'Redis',
        'AWS', 'Azure', 'GCP', 'Docker', 'Kubernetes', 'Jenkins',
        'Git', 'GitHub', 'GitLab', 'CI/CD', 'DevOps',
        'Machine Learning', 'AI', 'Data Science', 'Analytics',
        'REST API', 'GraphQL', 'Microservices', 'Agile', 'Scrum'
    ]
    
    found_keywords = []
    text_lower = text.lower()
    
    # Check for tech keywords
    for keyword in tech_keywords:
        if keyword.lower() in text_lower:
            found_keywords.append(keyword)
    
    # Extract other potential keywords using simple patterns
    words = re.findall(r'\b[A-Za-z]{3,}\b', text)
    
    # Filter for likely keywords (capitalized terms, repeated terms)
    word_freq = {}
    for word in words:
        if len(word) >= 3 and word.isalpha():
            word_freq[word] = word_freq.get(word, 0) + 1
    
    # Add frequent or important-seeming words
    for word, freq in word_freq.items():
        if freq >= 2 or (word[0].isupper() and len(word) >= 4):
            if word not in found_keywords and len(found_keywords) < 30:
                found_keywords.append(word)
    
    return found_keywords[:25]  # Limit to top 25 keywords