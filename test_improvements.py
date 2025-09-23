#!/usr/bin/env python3
"""
Test script to validate the improved ATS score checker functionality
"""

import os
import sys

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_document_detection():
    """Test document type detection functionality"""
    print("=" * 60)
    print("TESTING DOCUMENT TYPE DETECTION")
    print("=" * 60)
    
    try:
        from utils.parser import is_resume_document, get_document_analysis
        
        # Test with resume-like content
        resume_content = """
        John Doe
        Email: john.doe@email.com
        Phone: (555) 123-4567
        
        EXPERIENCE
        Software Engineer at TechCorp (2020-2023)
        - Developed web applications using Python and React
        - Implemented CI/CD pipelines with Jenkins
        - Collaborated with cross-functional teams
        
        EDUCATION
        Bachelor of Science in Computer Science
        University of Technology, 2020
        
        SKILLS
        Python, JavaScript, React, Node.js, SQL, AWS
        """
        
        # Test with non-resume content
        non_resume_content = """
        QUARTERLY FINANCIAL REPORT
        
        Executive Summary
        This report provides an overview of our financial performance for Q3 2023.
        
        Revenue Analysis
        Total revenue increased by 15% compared to the previous quarter.
        The company's balance sheet shows strong liquidity position.
        
        Methodology
        We used standard accounting principles for this analysis.
        """
        
        print("Testing resume content...")
        is_resume, reason, confidence = is_resume_document(resume_content)
        print(f"Result: {'✅ RESUME' if is_resume else '❌ NOT RESUME'}")
        print(f"Confidence: {confidence:.2%}")
        print(f"Reason: {reason}")
        print()
        
        print("Testing non-resume content...")
        is_resume, reason, confidence = is_resume_document(non_resume_content)
        print(f"Result: {'✅ RESUME' if is_resume else '❌ NOT RESUME'}")
        print(f"Confidence: {confidence:.2%}")
        print(f"Reason: {reason}")
        print()
        
        print("Testing document analysis...")
        analysis = get_document_analysis(resume_content)
        print(f"Document Type: {analysis['document_type']}")
        print(f"Is Resume: {analysis['is_resume']}")
        print(f"Content Metrics: {analysis['content_metrics']}")
        
        print("✅ Document detection tests completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Document detection test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_enhanced_analysis():
    """Test enhanced LLM analysis functions"""
    print("\n" + "=" * 60)
    print("TESTING ENHANCED ANALYSIS FUNCTIONS")
    print("=" * 60)
    
    try:
        from utils.llm_client import (
            extract_keywords_from_text, 
            create_enhanced_fallback_analysis,
            validate_and_enhance_result
        )
        
        # Test keyword extraction
        job_description = """
        We are looking for a Senior Python Developer with experience in:
        - Python, Django, Flask
        - React, JavaScript, HTML, CSS
        - AWS, Docker, Kubernetes
        - PostgreSQL, Redis
        - Machine Learning, Data Science
        - Agile methodology, CI/CD
        """
        
        print("Testing keyword extraction...")
        keywords = extract_keywords_from_text(job_description)
        print(f"Extracted keywords: {keywords}")
        print()
        
        # Test enhanced fallback analysis
        resume_text = """
        Jane Smith
        jane.smith@email.com
        
        EXPERIENCE
        Python Developer at DataCorp
        - Built web applications using Django
        - Worked with PostgreSQL databases
        - Used Git for version control
        
        SKILLS
        Python, JavaScript, SQL
        """
        
        print("Testing enhanced fallback analysis...")
        result = create_enhanced_fallback_analysis(resume_text, job_description)
        print(f"ATS Score: {result['ats_score']}")
        print(f"Matched Keywords: {result['matched_keywords']}")
        print(f"Missing Keywords: {result['missing_keywords'][:5]}...")  # Show first 5
        print(f"Score Breakdown: {result['score_breakdown']}")
        print()
        
        # Test result validation
        print("Testing result validation...")
        test_result = {
            'ats_score': 75,
            'matched_keywords': ['Python', 'JavaScript'],
            'missing_keywords': ['AWS', 'Docker'],
            'detailed_suggestions': [
                {'category': 'Skills', 'solution': 'Add cloud technologies'}
            ]
        }
        
        validated = validate_and_enhance_result(test_result, resume_text, job_description)
        print(f"Validated Score: {validated['ats_score']}")
        print(f"Has Score Breakdown: {'score_breakdown' in validated}")
        print(f"Has Legacy Suggestions: {'suggestions' in validated}")
        
        print("✅ Enhanced analysis tests completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Enhanced analysis test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_scoring_accuracy():
    """Test scoring accuracy improvements"""
    print("\n" + "=" * 60)
    print("TESTING SCORING ACCURACY")
    print("=" * 60)
    
    try:
        from utils.llm_client import create_enhanced_fallback_analysis
        
        # Test case 1: Strong resume
        strong_resume = """
        John Smith
        john.smith@email.com
        (555) 123-4567
        
        PROFESSIONAL EXPERIENCE
        Senior Python Developer at TechCorp (2019-2023)
        - Developed 15+ web applications using Python, Django, and React
        - Implemented AWS cloud infrastructure serving 100K+ users
        - Led team of 5 developers using Agile methodologies
        - Increased system performance by 40% through optimization
        
        EDUCATION
        Master of Science in Computer Science
        MIT, 2019
        GPA: 3.8/4.0
        
        TECHNICAL SKILLS
        Python, JavaScript, React, Django, AWS, Docker, PostgreSQL
        Machine Learning, Data Science, CI/CD, Git
        """
        
        # Test case 2: Weak resume
        weak_resume = """
        Bob Jones
        
        I worked at some companies doing computer stuff.
        I know how to use computers and can type fast.
        I went to school.
        """
        
        job_description = """
        Senior Python Developer
        Requirements:
        - 5+ years Python experience
        - React, JavaScript, HTML, CSS
        - AWS, Docker, Kubernetes
        - PostgreSQL, Redis
        - Machine Learning experience
        - Bachelor's degree in Computer Science
        """
        
        print("Analyzing strong resume...")
        strong_result = create_enhanced_fallback_analysis(strong_resume, job_description)
        print(f"Strong Resume Score: {strong_result['ats_score']}/100")
        print(f"Keywords Found: {len(strong_result['matched_keywords'])}")
        print()
        
        print("Analyzing weak resume...")
        weak_result = create_enhanced_fallback_analysis(weak_resume, job_description)
        print(f"Weak Resume Score: {weak_result['ats_score']}/100")
        print(f"Keywords Found: {len(weak_result['matched_keywords'])}")
        print()
        
        # Validate that strong resume scores higher than weak resume
        if strong_result['ats_score'] > weak_result['ats_score']:
            print("✅ Scoring accuracy test passed! Strong resume scored higher.")
            score_diff = strong_result['ats_score'] - weak_result['ats_score']
            print(f"Score difference: {score_diff} points")
        else:
            print("❌ Scoring accuracy test failed! Strong resume should score higher.")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Scoring accuracy test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def run_all_tests():
    """Run all validation tests"""
    print("🧪 STARTING VALIDATION TESTS FOR IMPROVED ATS CHECKER")
    print("=" * 80)
    
    tests = [
        ("Document Type Detection", test_document_detection),
        ("Enhanced Analysis Functions", test_enhanced_analysis),
        ("Scoring Accuracy", test_scoring_accuracy)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n🔄 Running {test_name}...")
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name} PASSED")
            else:
                print(f"❌ {test_name} FAILED")
        except Exception as e:
            print(f"❌ {test_name} FAILED with exception: {e}")
    
    print("\n" + "=" * 80)
    print("📊 TEST SUMMARY")
    print("=" * 80)
    print(f"Total Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Success Rate: {(passed/total)*100:.1f}%")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! The improvements are working correctly.")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please review the issues above.")
    
    return passed == total

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)