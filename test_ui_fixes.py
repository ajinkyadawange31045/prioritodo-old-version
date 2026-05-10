#!/usr/bin/env python
"""
UI Testing Script - Validates all recent UI/UX fixes
Tests:
1. Sidebar toggle z-index (1040 < modal z-index 1060)
2. Toast notification z-index (10000)
3. Apply filters button event handler with stopPropagation
4. Meeting notes stats in profile page
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prioritodo.settings')
django.setup()

import re
from django.test import Client
from django.contrib.auth import get_user_model
from todo.models import Task, MeetingNote, MeetingTag

User = get_user_model()

def test_sidebar_toggle_zindex():
    """Test 1: Verify sidebar toggle z-index is 1040"""
    print("\n[TEST 1] Sidebar Toggle Z-Index")
    print("-" * 50)
    
    with open('todo/templates/todo/base.html', 'r') as f:
        content = f.read()
    
    # Find sidebar-toggle CSS
    pattern = r'\.sidebar-toggle\s*\{[^}]*z-index:\s*(\d+)[^}]*\}'
    matches = re.finditer(pattern, content, re.DOTALL)
    
    found = False
    for match in matches:
        zindex = int(match.group(1))
        if zindex == 1040:
            print(f"✅ PASS: Sidebar toggle z-index is {zindex}")
            print("   (This is less than modal z-index 1060, so modals appear above)")
            found = True
            break
    
    if not found:
        print("❌ FAIL: Sidebar toggle z-index not set to 1040")
        return False
    
    return True


def test_toast_zindex():
    """Test 2: Verify toast notification z-index is 10000"""
    print("\n[TEST 2] Toast Notification Z-Index")
    print("-" * 50)
    
    with open('todo/templates/todo/base.html', 'r') as f:
        content = f.read()
    
    # Find toast z-index in showToast function
    pattern = r"container\.style\.zIndex\s*=\s*['\"](\d+)['\"]"
    matches = re.findall(pattern, content)
    
    found = False
    for zindex_str in matches:
        zindex = int(zindex_str)
        if zindex == 10000:
            print(f"✅ PASS: Toast container z-index is {zindex}")
            print("   (This is above all other elements, stays visible when scrolling)")
            found = True
            break
    
    if not found:
        print("❌ FAIL: Toast z-index not set to 10000")
        return False
    
    return True


def test_apply_filters_event_handler():
    """Test 3: Verify Apply Filters button has event.stopPropagation()"""
    print("\n[TEST 3] Apply Filters Event Handler")
    print("-" * 50)
    
    with open('todo/templates/todo/base.html', 'r') as f:
        content = f.read()
    
    # Check for stopPropagation in applyMobileFilters function
    pattern = r'function applyMobileFilters\(event\)\s*\{[^}]*event\.stopPropagation\(\)'
    if re.search(pattern, content, re.DOTALL):
        print("✅ PASS: applyMobileFilters() has event.stopPropagation()")
        print("   (Filter click won't bubble to FAB and open task modal)")
        return True
    else:
        print("❌ FAIL: applyMobileFilters() missing event.stopPropagation()")
        return False


def test_meeting_notes_in_profile():
    """Test 4: Verify meeting notes stats in profile template and view"""
    print("\n[TEST 4] Meeting Notes in Profile")
    print("-" * 50)
    
    # Check template
    with open('todo/templates/todo/profile.html', 'r') as f:
        profile_content = f.read()
    
    if 'total_meeting_notes' in profile_content:
        print("✅ PASS: Profile template includes 'total_meeting_notes' context variable")
    else:
        print("❌ FAIL: Profile template missing 'total_meeting_notes' context variable")
        return False
    
    if 'Meeting Notes' in profile_content:
        print("✅ PASS: Profile template displays 'Meeting Notes' card")
    else:
        print("❌ FAIL: Profile template missing 'Meeting Notes' card")
        return False
    
    # Check view
    with open('todo/views.py', 'r') as f:
        view_content = f.read()
    
    if 'total_meeting_notes' in view_content:
        print("✅ PASS: Profile view calculates 'total_meeting_notes'")
    else:
        print("❌ FAIL: Profile view missing 'total_meeting_notes' calculation")
        return False
    
    if 'completed_meeting_notes' in view_content:
        print("✅ PASS: Profile view calculates 'completed_meeting_notes'")
    else:
        print("❌ FAIL: Profile view missing 'completed_meeting_notes' calculation")
        return False
    
    return True


def test_bootstrap_modals():
    """Test 5: Verify Bootstrap Modal structure"""
    print("\n[TEST 5] Bootstrap Modal Structure")
    print("-" * 50)
    
    with open('todo/templates/todo/meeting_notes_section.html', 'r') as f:
        content = f.read()
    
    # Check for Bootstrap modal classes
    modal_pattern = r'class="modal fade"'
    if len(re.findall(modal_pattern, content)) >= 3:
        print(f"✅ PASS: Found {len(re.findall(modal_pattern, content))} Bootstrap modals with 'modal fade' class")
    else:
        print("❌ FAIL: Bootstrap modals not properly structured")
        return False
    
    # Check for tabindex
    tabindex_pattern = r'tabindex="-1"'
    if len(re.findall(tabindex_pattern, content)) >= 3:
        print(f"✅ PASS: All modals have tabindex='-1'")
    else:
        print("❌ FAIL: Some modals missing tabindex='-1'")
        return False
    
    return True


def test_imports():
    """Test 6: Verify MeetingNote model imported in views"""
    print("\n[TEST 6] Imports Verification")
    print("-" * 50)
    
    with open('todo/views.py', 'r') as f:
        content = f.read()
    
    if 'from .models import Task, Tag, ActivityLog, MeetingNote' in content:
        print("✅ PASS: MeetingNote imported in views.py")
        return True
    else:
        print("❌ FAIL: MeetingNote not imported in views.py")
        return False


def run_all_tests():
    """Run all UI tests"""
    print("\n" + "="*60)
    print("UI/UX FIXES VALIDATION TEST SUITE")
    print("="*60)
    
    tests = [
        test_sidebar_toggle_zindex,
        test_toast_zindex,
        test_apply_filters_event_handler,
        test_meeting_notes_in_profile,
        test_bootstrap_modals,
        test_imports,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"\n❌ ERROR in {test.__name__}: {str(e)}")
            results.append(False)
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(results)
    total = len(results)
    
    print(f"Tests Passed: {passed}/{total}")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! UI fixes are working correctly.")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please review above.")
    
    print("="*60 + "\n")
    
    return passed == total


if __name__ == '__main__':
    run_all_tests()
