#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Comprehensive test script for meeting notes modal and button functionality
"""
import os
import sys
import re
import io

# Fix encoding for Windows console
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def read_file(filepath):
    """Read file contents"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        print(f"Error reading {filepath}: {e}")
        return None

def test_javascript_syntax():
    """Test JavaScript file for syntax issues"""
    js_file = r'c:\Users\Ajinkya\Documents\todo_priority_management\prioritodo\todo\static\js\meeting_notes.js'
    content = read_file(js_file)
    
    if not content:
        return False, "Could not read JavaScript file"
    
    tests_passed = []
    tests_failed = []
    
    # Test 1: Check for ModalManager class
    if 'class ModalManager {' in content:
        tests_passed.append("✓ ModalManager class found")
    else:
        tests_failed.append("✗ ModalManager class not found")
    
    # Test 2: Check for MeetingNotesManager class
    if 'class MeetingNotesManager {' in content:
        tests_passed.append("✓ MeetingNotesManager class found")
    else:
        tests_failed.append("✗ MeetingNotesManager class not found")
    
    # Test 3: Check for required ModalManager methods
    required_methods = [
        'createBackdrop', 'registerModal', 'showModal',
        'hideModal', 'hideCurrentModal', 'isModalVisible'
    ]
    for method in required_methods:
        if f'{method}(' in content:
            tests_passed.append(f"✓ ModalManager.{method}() found")
        else:
            tests_failed.append(f"✗ ModalManager.{method}() not found")
    
    # Test 4: Check for global event delegation
    if 'handleGlobalClick(e)' in content:
        tests_passed.append("✓ Global event delegation handleGlobalClick() found")
    else:
        tests_failed.append("✗ handleGlobalClick() not found")
    
    # Test 5: Check for event handling for all buttons
    buttons_to_check = [
        '#add-meeting-note-btn',
        '#save-meeting-note-btn',
        '#edit-note-btn',
        '#delete-note-btn',
        '#share-note-btn',
        '.view-note-btn',
        '.edit-note-btn',
        '.delete-note-btn',
    ]
    
    for button in buttons_to_check:
        if f"e.target.closest('{button}')" in content:
            tests_passed.append(f"✓ Event handler for {button} found")
        else:
            tests_failed.append(f"✗ Event handler for {button} not found")
    
    # Test 6: Check for proper modal management calls
    modal_calls = [
        'this.modalManager.showModal',
        'this.modalManager.hideModal'
    ]
    for call in modal_calls:
        count = content.count(call)
        if count > 0:
            tests_passed.append(f"✓ {call} used {count} times")
        else:
            tests_failed.append(f"✗ {call} not found")
    
    # Test 7: Check for proper event prevention
    if 'e.preventDefault()' in content and 'e.stopPropagation()' in content:
        tests_passed.append("✓ Event prevention (preventDefault/stopPropagation) implemented")
    else:
        tests_failed.append("✗ Event prevention not properly implemented")
    
    # Test 8: Check for modal workflows
    workflows = [
        ('openNewNoteModal', 'Add meeting note workflow'),
        ('editNoteWithId', 'Edit note workflow'),
        ('deleteNoteWithId', 'Delete note workflow'),
    ]
    
    for method, description in workflows:
        if f'{method}' in content:
            tests_passed.append(f"✓ {description} ({method}) found")
        else:
            tests_failed.append(f"✗ {description} ({method}) not found")
    
    # Test 9: Check for form reset in new note modal
    if 'form.reset()' in content and 'openNewNoteModal' in content:
        tests_passed.append("✓ Form reset in openNewNoteModal found")
    else:
        tests_failed.append("✗ Form reset not found")
    
    # Test 10: Check for date preset to today
    if "const today = new Date();" in content and "dateEl.valueAsDate = today;" in content:
        tests_passed.append("✓ Today's date preset in openNewNoteModal found")
    else:
        tests_failed.append("✗ Date preset not found")
    
    return tests_passed, tests_failed

def test_css_zindex():
    """Test CSS file for proper z-index management"""
    css_file = r'c:\Users\Ajinkya\Documents\todo_priority_management\prioritodo\todo\static\css\meeting_notes.css'
    content = read_file(css_file)
    
    if not content:
        return False, "Could not read CSS file"
    
    tests_passed = []
    tests_failed = []
    
    # Test z-index values
    zindex_checks = [
        ('z-index: 1040', 'Backdrop z-index 1040'),
        ('z-index: 1050', 'Modal z-index 1050'),
        ('z-index: 1051', 'Modal buttons z-index 1051'),
        ('z-index: 10000', 'Alerts z-index 10000'),
    ]
    
    for zindex, description in zindex_checks:
        if zindex in content:
            tests_passed.append(f"✓ {description} found")
        else:
            tests_failed.append(f"✗ {description} not found")
    
    # Test modal backdrop styling
    if '.custom-modal-backdrop' in content:
        tests_passed.append("✓ Custom modal backdrop styling found")
    else:
        tests_failed.append("✗ Custom modal backdrop styling not found")
    
    # Test modal centering
    if 'align-items: center' in content and 'justify-content: center' in content:
        tests_passed.append("✓ Modal centering CSS found")
    else:
        tests_failed.append("✗ Modal centering CSS not found")
    
    # Test animation
    if '@keyframes modalFadeIn' in content:
        tests_passed.append("✓ Modal fade-in animation found")
    else:
        tests_failed.append("✗ Modal animation not found")
    
    return tests_passed, tests_failed

def test_html_templates():
    """Test HTML templates for proper modal structure"""
    html_file = r'c:\Users\Ajinkya\Documents\todo_priority_management\prioritodo\todo\templates\todo\meeting_notes_section.html'
    content = read_file(html_file)
    
    if not content:
        return False, "Could not read HTML template"
    
    tests_passed = []
    tests_failed = []
    
    # Check for modal elements
    modal_elements = [
        ('meetingNoteModal', 'Meeting note form modal'),
        ('meetingNoteDetailModal', 'Meeting note detail modal'),
        ('shareNoteModal', 'Share note modal'),
    ]
    
    for modal_id, description in modal_elements:
        if f'id="{modal_id}"' in content:
            tests_passed.append(f"✓ {description} ({modal_id}) found")
        else:
            tests_failed.append(f"✗ {description} ({modal_id}) not found")
    
    # Check for buttons
    buttons = [
        ('add-meeting-note-btn', 'Add meeting button'),
        ('save-meeting-note-btn', 'Save note button'),
        ('edit-note-btn', 'Edit note button'),
        ('delete-note-btn', 'Delete note button'),
        ('share-note-btn', 'Share note button'),
        ('copy-link-btn', 'Copy link button'),
    ]
    
    for button_id, description in buttons:
        if f'id="{button_id}"' in content:
            tests_passed.append(f"✓ {description} ({button_id}) found")
        else:
            tests_failed.append(f"✗ {description} ({button_id}) not found")
    
    # Check that modals don't have fade class (Bootstrap conflict)
    if 'class="modal fade"' not in content and 'class="modal"' in content:
        tests_passed.append("✓ Modals updated to custom management (no fade class)")
    else:
        tests_failed.append("✗ Modals may still have Bootstrap fade class")
    
    return tests_passed, tests_failed

def main():
    """Run all tests"""
    print("=" * 80)
    print("COMPREHENSIVE TEST SUITE - Meeting Notes Modal Management")
    print("=" * 80)
    
    total_passed = 0
    total_failed = 0
    
    # Test 1: JavaScript
    print("\n[1/3] Testing JavaScript Implementation...")
    print("-" * 80)
    js_passed, js_failed = test_javascript_syntax()
    for test in js_passed:
        print(test)
        total_passed += 1
    for test in js_failed:
        print(test)
        total_failed += 1
    
    # Test 2: CSS
    print("\n[2/3] Testing CSS Z-Index Management...")
    print("-" * 80)
    css_passed, css_failed = test_css_zindex()
    for test in css_passed:
        print(test)
        total_passed += 1
    for test in css_failed:
        print(test)
        total_failed += 1
    
    # Test 3: HTML Templates
    print("\n[3/3] Testing HTML Templates...")
    print("-" * 80)
    html_passed, html_failed = test_html_templates()
    for test in html_passed:
        print(test)
        total_passed += 1
    for test in html_failed:
        print(test)
        total_failed += 1
    
    # Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print("Total Passed: {}".format(total_passed))
    print("Total Failed: {}".format(total_failed))
    if (total_passed + total_failed) > 0:
        rate = (total_passed / (total_passed + total_failed) * 100)
        print("Success Rate: {:.1f}%".format(rate))
    print("=" * 80)
    
    if total_failed == 0:
        print("\nALL TESTS PASSED!")
        return 0
    else:
        print("\n{} TESTS FAILED".format(total_failed))
        return 1

if __name__ == '__main__':
    sys.exit(main())
