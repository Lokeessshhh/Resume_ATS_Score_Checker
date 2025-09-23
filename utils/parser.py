"""
Text extraction utilities for resume files
Supports PDF, DOCX, and TXT formats
"""

import io
import re
from typing import Union, Tuple
import streamlit as st

def extract_text(uploaded_file) -> str:
    """
    Extract text from uploaded resume file
    
    Args:
        uploaded_file: Streamlit uploaded file object
    
    Returns:
        str: Extracted text content
    
    Raises:
        ValueError: If file format is not supported or libraries are missing
        Exception: For other processing errors
    """
    
    if uploaded_file is None:
        raise ValueError("No file uploaded")
    
    file_extension = uploaded_file.name.lower().split('.')[-1]
    
    try:
        if file_extension == 'txt':
            return extract_text_from_txt(uploaded_file)
        elif file_extension == 'pdf':
            return extract_text_from_pdf(uploaded_file)
        elif file_extension in ['docx', 'doc']:
            return extract_text_from_docx(uploaded_file)
        else:
            raise ValueError(f"Unsupported file format: {file_extension}")
    
    except Exception as e:
        raise Exception(f"Error processing {file_extension.upper()} file: {str(e)}")

def is_resume_document(text: str) -> Tuple[bool, str, float]:
    """
    Analyze if the document is a resume/CV based on content patterns
    
    Args:
        text (str): Extracted text from document
    
    Returns:
        Tuple[bool, str, float]: (is_resume, reason, confidence_score)
    """
    if not text or len(text.strip()) < 50:
        return False, "Document too short or empty", 0.0
    
    text_lower = text.lower()
    
    # Resume indicators (positive signals)
    resume_keywords = [
        # Contact information
        'email', 'phone', 'address', 'linkedin', 'github',
        # Career sections
        'experience', 'education', 'skills', 'qualifications', 'summary',
        'objective', 'profile', 'projects', 'achievements', 'accomplishments',
        'certifications', 'awards', 'publications', 'references',
        # Work history indicators
        'employment', 'work history', 'professional experience', 'career',
        'internship', 'volunteer', 'freelance',
        # Education indicators
        'university', 'college', 'degree', 'bachelor', 'master', 'phd',
        'graduation', 'gpa', 'academic',
        # Skills indicators
        'technical skills', 'soft skills', 'programming', 'languages',
        'competencies', 'expertise'
    ]
    
    # Non-resume indicators (negative signals)
    non_resume_keywords = [
        # Business documents
        'invoice', 'receipt', 'bill', 'payment', 'transaction',
        'contract', 'agreement', 'terms and conditions',
        # Academic papers
        'abstract', 'methodology', 'conclusion', 'bibliography', 'references cited',
        'literature review', 'research paper', 'thesis',
        # Reports
        'executive summary', 'quarterly report', 'annual report',
        'financial statement', 'balance sheet',
        # Other documents
        'manual', 'instructions', 'tutorial', 'cookbook', 'recipe',
        'news article', 'blog post', 'press release'
    ]
    
    # Count matches
    resume_score = sum(1 for keyword in resume_keywords if keyword in text_lower)
    non_resume_score = sum(1 for keyword in non_resume_keywords if keyword in text_lower)
    
    # Check for common resume patterns
    pattern_score = 0
    
    # Email pattern
    if re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text):
        pattern_score += 2
    
    # Phone pattern
    if re.search(r'\b(?:\+?1[-.]?)?(?:\(?[0-9]{3}\)?[-.]?)?[0-9]{3}[-.]?[0-9]{4}\b', text):
        pattern_score += 2
    
    # Date patterns (employment dates)
    if re.search(r'\b(?:19|20)\d{2}\b.*?(?:present|current|now|19|20)\d{2}\b', text_lower):
        pattern_score += 1
    
    # Work duration patterns
    if re.search(r'\b\d+\s*(?:years?|months?)\b', text_lower):
        pattern_score += 1
    
    # Section headers pattern
    section_headers = ['experience', 'education', 'skills', 'summary', 'objective']
    header_count = sum(1 for header in section_headers if header in text_lower)
    if header_count >= 2:
        pattern_score += header_count
    
    # Calculate confidence score
    total_positive = resume_score + pattern_score
    total_negative = non_resume_score
    
    # Confidence calculation
    if total_positive == 0 and total_negative == 0:
        confidence = 0.3  # Low confidence for unclear documents
        is_resume = False
        reason = "No clear indicators found"
    elif total_negative > total_positive:
        confidence = min(0.9, (total_negative / (total_positive + total_negative)) * 0.8 + 0.1)
        is_resume = False
        reason = f"Document appears to be non-resume type (score: -{total_negative})"
    else:
        confidence = min(0.95, (total_positive / (total_positive + total_negative + 1)) * 0.8 + 0.15)
        is_resume = confidence > 0.6
        if is_resume:
            reason = f"Document contains resume indicators (score: +{total_positive})"
        else:
            reason = f"Weak resume indicators (score: +{total_positive})"
    
    return is_resume, reason, confidence

def extract_text_from_txt(uploaded_file) -> str:
    """
    Extract text from TXT file
    
    Args:
        uploaded_file: Streamlit uploaded file object
    
    Returns:
        str: Text content
    """
    try:
        # Try UTF-8 first
        content = uploaded_file.read().decode('utf-8')
    except UnicodeDecodeError:
        # Fallback to latin-1 if UTF-8 fails
        uploaded_file.seek(0)
        content = uploaded_file.read().decode('latin-1', errors='ignore')
    
    return clean_text(content)

def extract_text_from_pdf(uploaded_file) -> str:
    """
    Extract text from PDF file using pypdf
    
    Args:
        uploaded_file: Streamlit uploaded file object
    
    Returns:
        str: Extracted text content
    
    Raises:
        ValueError: If pypdf is not available
    """
    try:
        from pypdf import PdfReader
        print(f"DEBUG: pypdf imported successfully")
    except ImportError:
        try:
            import PyPDF2
            from PyPDF2 import PdfReader
            print(f"DEBUG: PyPDF2 imported as fallback, version: {PyPDF2.__version__}")
        except ImportError as e:
            print(f"DEBUG: Both pypdf and PyPDF2 import failed: {e}")
            raise ValueError("pypdf or PyPDF2 library is required for PDF processing. Please install with: pip install pypdf")
    
    try:
        # Create a PDF reader object
        pdf_reader = PdfReader(io.BytesIO(uploaded_file.read()))
        
        text_content = []
        
        # Extract text from each page
        for page_num, page in enumerate(pdf_reader.pages):
            page_text = page.extract_text()
            text_content.append(page_text)
            print(f"DEBUG: Page {page_num + 1}: {len(page_text)} characters")
        
        # Combine all pages
        full_text = '\n'.join(text_content)
        print(f"DEBUG: Total extracted text: {len(full_text)} characters")
        
        if not full_text.strip():
            raise Exception("No text could be extracted from the PDF. The file might be image-based or corrupted.")
        
        return clean_text(full_text)
    
    except Exception as e:
        print(f"DEBUG: Exception in PDF processing: {e}")
        raise Exception(f"Failed to process PDF: {str(e)}")

def extract_text_from_docx(uploaded_file) -> str:
    """
    Extract text from DOCX file using python-docx
    
    Args:
        uploaded_file: Streamlit uploaded file object
    
    Returns:
        str: Extracted text content
    
    Raises:
        ValueError: If python-docx is not available
    """
    try:
        from docx import Document
    except ImportError:
        raise ValueError("python-docx library is required for DOCX processing. Please install it with: pip install python-docx")
    
    try:
        # Create a Document object
        doc = Document(io.BytesIO(uploaded_file.read()))
        
        text_content = []
        
        # Extract text from paragraphs
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_content.append(paragraph.text)
        
        # Extract text from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        text_content.append(cell.text)
        
        full_text = '\n'.join(text_content)
        
        if not full_text.strip():
            raise Exception("No text could be extracted from the DOCX file.")
        
        return clean_text(full_text)
    
    except ImportError:
        raise ValueError("python-docx library is required for DOCX processing. Please install it with: pip install python-docx")
    except Exception as e:
        if "python-docx" in str(e):
            raise e
        else:
            raise Exception(f"Failed to process DOCX: {str(e)}")

def clean_text(text: str) -> str:
    """
    Clean and normalize extracted text
    
    Args:
        text (str): Raw extracted text
    
    Returns:
        str: Cleaned text
    """
    if not text:
        return ""
    
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove special characters that might interfere with processing
    text = re.sub(r'[^\w\s\-.,;:()\[\]@#%&*+=<>?/\\|"\'`~]', ' ', text)
    
    # Remove multiple consecutive spaces
    text = re.sub(r' +', ' ', text)
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    return text

def get_document_analysis(text: str) -> dict:
    """
    Comprehensive document analysis including type detection and basic content analysis
    
    Args:
        text (str): Extracted text from document
    
    Returns:
        dict: Analysis results including document type and basic metrics
    """
    is_resume, reason, confidence = is_resume_document(text)
    
    # Basic content metrics
    word_count = len(text.split())
    char_count = len(text)
    line_count = len(text.split('\n'))
    
    # Extract potential contact information
    email_matches = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
    phone_matches = re.findall(r'\b(?:\+?1[-.]?)?(?:\(?[0-9]{3}\)?[-.]?)?[0-9]{3}[-.]?[0-9]{4}\b', text)
    
    return {
        'is_resume': is_resume,
        'confidence': confidence,
        'reason': reason,
        'document_type': 'Resume/CV' if is_resume else 'Other Document',
        'content_metrics': {
            'word_count': word_count,
            'character_count': char_count,
            'line_count': line_count,
            'has_email': len(email_matches) > 0,
            'has_phone': len(phone_matches) > 0,
            'email_addresses': email_matches[:3],  # Limit to first 3
            'phone_numbers': phone_matches[:3]  # Limit to first 3
        }
    }