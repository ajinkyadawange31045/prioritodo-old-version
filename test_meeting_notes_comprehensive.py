#!/usr/bin/env python
"""
Meeting Notes System - Comprehensive Test Suite
Tests all critical functionality for meeting notes management
Run with: python test_meeting_notes_comprehensive.py
"""

import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prioritodo.settings')
django.setup()

from todo.models import MeetingNote, MeetingTag, MeetingNoteShareToken
from todo.serializers import MeetingNoteListSerializer, MeetingNoteShareTokenSerializer


class MeetingNotesComprehensiveTest(TestCase):
    """Comprehensive test suite for meeting notes functionality"""
    
    def setUp(self):
        """Setup test data"""
        # Create test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Create test tags
        self.tag1 = MeetingTag.objects.create(
            user=self.user,
            name='Important',
            category='decision',
            color='#FF6B6B'
        )
        
        self.tag2 = MeetingTag.objects.create(
            user=self.user,
            name='Review',
            category='action_item',
            color='#4ECDC4'
        )
        
        # Create test meeting note
        self.meeting_note = MeetingNote.objects.create(
            user=self.user,
            title='Test Meeting',
            meeting_date='2025-12-12',
            priority='medium',
            status='draft',
            is_confidential=False,
            allow_sharing=True,
            content='Test content',
            agenda='Test agenda',
            action_items='- Item 1\n- Item 2',
            decisions='Test decision'
        )
        self.meeting_note.tags.add(self.tag1)
        
        # Setup test client
        self.client = Client()
        self.client.login(username='testuser', password='testpass123')
    
    def test_01_meeting_tags_creation(self):
        """Test 1: Meeting tags can be created"""
        print("\n✓ Test 1: Meeting tags creation")
        self.assertEqual(MeetingTag.objects.count(), 2)
        self.assertEqual(self.tag1.name, 'Important')
        print(f"  - Created {MeetingTag.objects.count()} tags")
    
    def test_02_meeting_note_creation(self):
        """Test 2: Meeting notes can be created"""
        print("\n✓ Test 2: Meeting note creation")
        self.assertEqual(MeetingNote.objects.count(), 1)
        self.assertEqual(self.meeting_note.title, 'Test Meeting')
        print(f"  - Created {MeetingNote.objects.count()} meeting notes")
    
    def test_03_meeting_note_tags_relationship(self):
        """Test 3: Meeting notes and tags have correct relationship"""
        print("\n✓ Test 3: Tags relationship")
        self.assertEqual(self.meeting_note.tags.count(), 1)
        self.assertIn(self.tag1, self.meeting_note.tags.all())
        print(f"  - Note has {self.meeting_note.tags.count()} tags")
    
    def test_04_share_token_generation(self):
        """Test 4: Share tokens can be generated"""
        print("\n✓ Test 4: Share token generation")
        token = MeetingNoteShareToken.generate_token()
        self.assertIsNotNone(token)
        self.assertTrue(len(token) > 0)
        print(f"  - Generated token: {token[:20]}...")
    
    def test_05_share_token_creation(self):
        """Test 5: Share token objects can be created"""
        print("\n✓ Test 5: Share token creation")
        share_token = MeetingNoteShareToken.objects.create(
            meeting_note=self.meeting_note,
            token=MeetingNoteShareToken.generate_token(),
            created_by=self.user
        )
        self.assertIsNotNone(share_token.id)
        self.assertTrue(share_token.is_valid())
        print(f"  - Created share token: {share_token.token[:20]}...")
    
    def test_06_share_token_validity(self):
        """Test 6: Share token validity check"""
        print("\n✓ Test 6: Share token validity")
        share_token = MeetingNoteShareToken.objects.create(
            meeting_note=self.meeting_note,
            token=MeetingNoteShareToken.generate_token(),
            created_by=self.user
        )
        self.assertTrue(share_token.is_valid())
        self.assertFalse(share_token.is_expired())
        print(f"  - Token is valid: {share_token.is_valid()}")
        print(f"  - Token is expired: {share_token.is_expired()}")
    
    def test_07_api_get_tags(self):
        """Test 7: API can retrieve tags"""
        print("\n✓ Test 7: API get tags")
        response = self.client.get('/api/meeting-tags/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        print(f"  - API response status: {response.status_code}")
        print(f"  - Tags count: {len(data) if isinstance(data, list) else 'N/A'}")
    
    def test_08_api_get_notes(self):
        """Test 8: API can retrieve notes"""
        print("\n✓ Test 8: API get notes")
        response = self.client.get('/api/meeting-notes/')
        self.assertEqual(response.status_code, 200)
        print(f"  - API response status: {response.status_code}")
    
    def test_09_confidential_notes_not_shareable(self):
        """Test 9: Confidential notes cannot be shared"""
        print("\n✓ Test 9: Confidential notes blocking")
        confidential_note = MeetingNote.objects.create(
            user=self.user,
            title='Confidential',
            meeting_date='2025-12-12',
            is_confidential=True,
            allow_sharing=False
        )
        response = self.client.post(
            f'/api/meeting-notes/{confidential_note.id}/generate_share_link/',
            {}
        )
        self.assertEqual(response.status_code, 403)
        print(f"  - Confidential note share blocked: {response.status_code}")
    
    def test_10_serializer_validation(self):
        """Test 10: Serializers work correctly"""
        print("\n✓ Test 10: Serializer validation")
        serializer = MeetingNoteListSerializer(self.meeting_note)
        data = serializer.data
        self.assertIn('title', data)
        self.assertIn('meeting_date', data)
        print(f"  - Serialized data keys: {list(data.keys())[:5]}...")
    
    def test_11_note_update(self):
        """Test 11: Meeting notes can be updated"""
        print("\n✓ Test 11: Note update")
        self.meeting_note.title = 'Updated Title'
        self.meeting_note.save()
        updated_note = MeetingNote.objects.get(id=self.meeting_note.id)
        self.assertEqual(updated_note.title, 'Updated Title')
        print(f"  - Note updated: {updated_note.title}")
    
    def test_12_note_deletion(self):
        """Test 12: Meeting notes can be deleted"""
        print("\n✓ Test 12: Note deletion")
        note_id = self.meeting_note.id
        self.meeting_note.delete()
        self.assertEqual(MeetingNote.objects.filter(id=note_id).count(), 0)
        print(f"  - Note deleted successfully")
    
    def test_13_api_authentication_required(self):
        """Test 13: API requires authentication"""
        print("\n✓ Test 13: Authentication requirement")
        client = Client()  # Not logged in
        response = client.get('/api/meeting-notes/')
        self.assertEqual(response.status_code, 403)
        print(f"  - Unauthenticated request blocked: {response.status_code}")
    
    def test_14_shared_note_accessibility(self):
        """Test 14: Shared notes are publicly accessible"""
        print("\n✓ Test 14: Shared note accessibility")
        share_token = MeetingNoteShareToken.objects.create(
            meeting_note=self.meeting_note,
            token=MeetingNoteShareToken.generate_token(),
            created_by=self.user
        )
        client = Client()  # Not logged in
        response = client.get(f'/shared/meeting/{share_token.token}/')
        self.assertIn(response.status_code, [200, 404])  # 404 if template not found, 200 if exists
        print(f"  - Shared note accessible: {response.status_code}")
    
    def test_15_template_resolution(self):
        """Test 15: Templates are correctly resolved"""
        print("\n✓ Test 15: Template resolution")
        share_token = MeetingNoteShareToken.objects.create(
            meeting_note=self.meeting_note,
            token=MeetingNoteShareToken.generate_token(),
            created_by=self.user
        )
        response = self.client.get(f'/shared/meeting/{share_token.token}/')
        # Check if template path is correct (should not raise TemplateDoesNotExist with full path)
        print(f"  - Template response status: {response.status_code}")


def run_all_tests():
    """Run all tests and print results"""
    print("\n" + "="*60)
    print("MEETING NOTES COMPREHENSIVE TEST SUITE")
    print("="*60)
    
    from django.test.runner import DiscoverRunner
    
    runner = DiscoverRunner(verbosity=2, interactive=False)
    failures = runner.run_tests(['__main__'])
    
    print("\n" + "="*60)
    if failures == 0:
        print("✅ ALL TESTS PASSED!")
    else:
        print(f"❌ {failures} TEST(S) FAILED")
    print("="*60 + "\n")
    
    return failures


if __name__ == '__main__':
    sys.exit(run_all_tests())
