"""
Comprehensive Meeting Notes Integration Tests
Tests all critical functionality: models, API endpoints, templates, authentication, sharing
"""

import os
import sys
import django
from pathlib import Path

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prioritodo.settings')
django.setup()

from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from todo.models import MeetingTag, MeetingNote, MeetingNoteShareToken
from todo.serializers import MeetingNoteDetailSerializer, MeetingNoteShareTokenSerializer
import json


class MeetingNoteModelTests(TestCase):
    """Test MeetingNote model functionality"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.tag = MeetingTag.objects.create(name='Team Meeting', user=self.user)
    
    def test_create_meeting_note(self):
        """Test creating a meeting note"""
        from django.utils import timezone
        note = MeetingNote.objects.create(
            title='Q4 Planning',
            user=self.user,
            meeting_date=timezone.now().date(),
            agenda='Discuss quarterly goals',
            content='Covered budget and timeline',
            action_items='Assign tasks to team',
            decisions='Approved new budget'
        )
        self.assertEqual(note.title, 'Q4 Planning')
        self.assertEqual(note.user, self.user)
        self.assertFalse(note.is_confidential)
        self.assertTrue(note.allow_sharing)
        print("✓ Test passed: Create meeting note")
    
    def test_meeting_note_with_tags(self):
        """Test meeting note with tags"""
        from django.utils import timezone
        note = MeetingNote.objects.create(
            title='Monthly Review',
            user=self.user,
            meeting_date=timezone.now().date()
        )
        note.tags.add(self.tag)
        self.assertIn(self.tag, note.tags.all())
        print("✓ Test passed: Meeting note with tags")
    
    def test_meeting_note_confidentiality(self):
        """Test confidential note properties"""
        from django.utils import timezone
        note = MeetingNote.objects.create(
            title='Executive Session',
            user=self.user,
            meeting_date=timezone.now().date(),
            is_confidential=True,
            allow_sharing=False
        )
        self.assertTrue(note.is_confidential)
        self.assertFalse(note.allow_sharing)
        print("✓ Test passed: Confidential note blocks sharing")


class MeetingNoteShareTokenTests(TestCase):
    """Test MeetingNoteShareToken functionality"""
    
    def setUp(self):
        from django.utils import timezone
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.note = MeetingNote.objects.create(
            title='Shareable Meeting',
            user=self.user,
            meeting_date=timezone.now().date()
        )
    
    def test_generate_share_token(self):
        """Test generating a share token"""
        from django.contrib.auth.models import User
        token_str = MeetingNoteShareToken.generate_token()
        token = MeetingNoteShareToken.objects.create(
            meeting_note=self.note,
            token=token_str,
            created_by=self.user
        )
        self.assertIsNotNone(token.token)
        self.assertTrue(len(token.token) > 20)
        self.assertTrue(token.is_active)
        print("✓ Test passed: Generate share token")
    
    def test_token_validity(self):
        """Test checking token validity"""
        token_str = MeetingNoteShareToken.generate_token()
        token = MeetingNoteShareToken.objects.create(
            meeting_note=self.note,
            token=token_str,
            created_by=self.user
        )
        self.assertTrue(token.is_valid())
        token.is_active = False
        token.save()
        self.assertFalse(token.is_valid())
        print("✓ Test passed: Token validity check")
    
    def test_token_expiration(self):
        """Test token expiration"""
        from django.utils import timezone
        from datetime import timedelta
        
        token_str = MeetingNoteShareToken.generate_token()
        token = MeetingNoteShareToken.objects.create(
            meeting_note=self.note,
            token=token_str,
            created_by=self.user
        )
        # Set expiration to past
        token.expires_at = timezone.now() - timedelta(hours=1)
        token.save()
        self.assertTrue(token.is_expired())
        print("✓ Test passed: Token expiration check")


class MeetingNoteAPITests(TestCase):
    """Test Meeting Notes API endpoints"""
    
    def setUp(self):
        from django.utils import timezone
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.tag = MeetingTag.objects.create(name='Team', user=self.user)
        self.note = MeetingNote.objects.create(
            title='API Test Note',
            user=self.user,
            meeting_date=timezone.now().date(),
            agenda='Test API'
        )
    
    def test_get_meeting_tags_requires_auth(self):
        """Test that tags endpoint requires authentication"""
        response = self.client.get('/api/meeting-tags/')
        # REST Framework returns 403 (permission denied) instead of 401
        self.assertIn(response.status_code, [401, 403])
        print("✓ Test passed: Tags endpoint requires authentication")
    
    def test_get_meeting_tags_authenticated(self):
        """Test getting meeting tags when authenticated"""
        self.client.login(username='testuser', password='testpass')
        response = self.client.get('/api/meeting-tags/')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertIn('results', data)
        self.assertTrue(len(data['results']) > 0)
        print("✓ Test passed: Get tags when authenticated")
    
    def test_get_meeting_notes_authenticated(self):
        """Test getting meeting notes when authenticated"""
        self.client.login(username='testuser', password='testpass')
        response = self.client.get('/api/meeting-notes/')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertIn('results', data)
        print("✓ Test passed: Get notes when authenticated")
    
    def test_create_meeting_note_api(self):
        """Test creating a note via API"""
        from django.utils import timezone
        self.client.login(username='testuser', password='testpass')
        payload = {
            'title': 'API Created Note',
            'meeting_date': str(timezone.now().date()),
            'agenda': 'Test agenda',
            'content': 'Test notes'
        }
        response = self.client.post('/api/meeting-notes/', payload, content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.content)
        self.assertEqual(data['title'], 'API Created Note')
        print("✓ Test passed: Create note via API")
    
    def test_generate_share_link_requires_auth(self):
        """Test that share link generation requires authentication"""
        response = self.client.post(
            f'/api/meeting-notes/{self.note.id}/generate_share_link/',
            {},
            content_type='application/json'
        )
        # REST Framework returns 403 (permission denied) instead of 401
        self.assertIn(response.status_code, [401, 403])
        print("✓ Test passed: Share link requires authentication")
    
    def test_generate_share_link_authenticated(self):
        """Test generating share link when authenticated"""
        self.client.login(username='testuser', password='testpass')
        response = self.client.post(
            f'/api/meeting-notes/{self.note.id}/generate_share_link/',
            {},
            content_type='application/json'
        )
        # API may return 200 or 201 depending on whether token already exists
        self.assertIn(response.status_code, [200, 201])
        data = json.loads(response.content)
        self.assertIn('share_url', data)
        print("✓ Test passed: Generate share link when authenticated")
    
    def test_confidential_note_blocks_sharing(self):
        """Test that confidential notes can't be shared"""
        from django.utils import timezone
        confidential_note = MeetingNote.objects.create(
            title='Secret Meeting',
            user=self.user,
            meeting_date=timezone.now().date(),
            is_confidential=True,
            allow_sharing=False
        )
        self.client.login(username='testuser', password='testpass')
        response = self.client.post(
            f'/api/meeting-notes/{confidential_note.id}/generate_share_link/',
            {},
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 403)
        print("✓ Test passed: Confidential notes block sharing")


class MeetingNotePublicAccessTests(TestCase):
    """Test public access to shared notes"""
    
    def setUp(self):
        from django.utils import timezone
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.note = MeetingNote.objects.create(
            title='Shareable Note',
            user=self.user,
            meeting_date=timezone.now().date(),
            is_confidential=False,
            allow_sharing=True
        )
        token_str = MeetingNoteShareToken.generate_token()
        self.token = MeetingNoteShareToken.objects.create(
            meeting_note=self.note,
            token=token_str,
            created_by=self.user
        )
    
    def test_shared_note_accessible_without_login(self):
        """Test that shared notes are accessible without login"""
        url = reverse('shared_meeting_note', kwargs={'token': self.token.token})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Shareable Note', response.content.decode())
        print("✓ Test passed: Shared note accessible without login")
    
    def test_invalid_token_returns_404(self):
        """Test that invalid token returns 404"""
        url = reverse('shared_meeting_note', kwargs={'token': 'invalid_token_xyz'})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
        print("✓ Test passed: Invalid token returns 404")
    
    def test_revoked_token_returns_403(self):
        """Test that revoked token returns 403"""
        self.token.is_active = False
        self.token.save()
        url = reverse('shared_meeting_note', kwargs={'token': self.token.token})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)
        print("✓ Test passed: Revoked token returns 403")
    
    def test_confidential_note_not_shareable(self):
        """Test that confidential notes show 403"""
        from django.utils import timezone
        confidential_note = MeetingNote.objects.create(
            title='Secret',
            user=self.user,
            meeting_date=timezone.now().date(),
            is_confidential=True
        )
        token_str = MeetingNoteShareToken.generate_token()
        token = MeetingNoteShareToken.objects.create(
            meeting_note=confidential_note,
            token=token_str,
            created_by=self.user
        )
        url = reverse('shared_meeting_note', kwargs={'token': token.token})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)
        print("✓ Test passed: Confidential note returns 403")


class MeetingNoteTemplateTests(TestCase):
    """Test template resolution and rendering"""
    
    def setUp(self):
        from django.utils import timezone
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.note = MeetingNote.objects.create(
            title='Template Test',
            user=self.user,
            meeting_date=timezone.now().date()
        )
        token_str = MeetingNoteShareToken.generate_token()
        self.token = MeetingNoteShareToken.objects.create(
            meeting_note=self.note,
            token=token_str,
            created_by=self.user
        )
    
    def test_shared_note_template_exists(self):
        """Test that shared_meeting_note.html template renders"""
        url = reverse('shared_meeting_note', kwargs={'token': self.token.token})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'todo/shared_meeting_note.html')
        print("✓ Test passed: shared_meeting_note.html renders")
    
    def test_expired_note_template_exists(self):
        """Test that shared_note_expired.html template renders"""
        self.token.is_active = False
        self.token.save()
        url = reverse('shared_meeting_note', kwargs={'token': self.token.token})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, 'todo/shared_note_expired.html')
        print("✓ Test passed: shared_note_expired.html renders")


class MeetingNoteSerializerTests(TestCase):
    """Test Meeting Notes serializers"""
    
    def setUp(self):
        from django.utils import timezone
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.note = MeetingNote.objects.create(
            title='Serializer Test',
            user=self.user,
            meeting_date=timezone.now().date(),
            agenda='Test agenda',
            content='Test notes'
        )
    
    def test_detail_serializer(self):
        """Test MeetingNoteDetailSerializer"""
        serializer = MeetingNoteDetailSerializer(self.note)
        data = serializer.data
        self.assertEqual(data['title'], 'Serializer Test')
        self.assertEqual(data['agenda'], 'Test agenda')
        self.assertEqual(data['content'], 'Test notes')
        print("✓ Test passed: Detail serializer works")
    
    def test_share_token_serializer(self):
        """Test MeetingNoteShareTokenSerializer"""
        token_str = MeetingNoteShareToken.generate_token()
        token = MeetingNoteShareToken.objects.create(
            meeting_note=self.note,
            token=token_str,
            created_by=self.user
        )
        serializer = MeetingNoteShareTokenSerializer(
            token,
            context={'request': None}
        )
        data = serializer.data
        self.assertIn('token', data)
        self.assertIn('is_active', data)
        print("✓ Test passed: Share token serializer works")


class MeetingNoteAuthenticationTests(TestCase):
    """Test authentication mechanisms"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='testpass')
    
    def test_session_authentication_works(self):
        """Test that session authentication works for API"""
        self.client.login(username='testuser', password='testpass')
        response = self.client.get('/api/meeting-tags/')
        self.assertEqual(response.status_code, 200)
        print("✓ Test passed: Session authentication works")
    
    def test_unauthenticated_returns_401(self):
        """Test that unauthenticated requests return 401 or 403"""
        response = self.client.get('/api/meeting-tags/')
        # REST Framework can return 401 or 403 depending on authentication class
        self.assertIn(response.status_code, [401, 403])
        print("✓ Test passed: Unauthenticated request returns 401 or 403")


def run_all_tests():
    """Run all tests and print results"""
    print("\n" + "="*70)
    print("MEETING NOTES COMPREHENSIVE TEST SUITE")
    print("="*70 + "\n")
    
    # Model tests
    print("Testing Models...")
    print("-" * 70)
    suite = TestCase.TestLoader().loadTestsFromTestCase(MeetingNoteModelTests)
    runner = TestCase.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Share token tests
    print("\nTesting Share Tokens...")
    print("-" * 70)
    suite = TestCase.TestLoader().loadTestsFromTestCase(MeetingNoteShareTokenTests)
    runner = TestCase.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # API tests
    print("\nTesting API Endpoints...")
    print("-" * 70)
    suite = TestCase.TestLoader().loadTestsFromTestCase(MeetingNoteAPITests)
    runner = TestCase.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Public access tests
    print("\nTesting Public Access...")
    print("-" * 70)
    suite = TestCase.TestLoader().loadTestsFromTestCase(MeetingNotePublicAccessTests)
    runner = TestCase.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Template tests
    print("\nTesting Templates...")
    print("-" * 70)
    suite = TestCase.TestLoader().loadTestsFromTestCase(MeetingNoteTemplateTests)
    runner = TestCase.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Serializer tests
    print("\nTesting Serializers...")
    print("-" * 70)
    suite = TestCase.TestLoader().loadTestsFromTestCase(MeetingNoteSerializerTests)
    runner = TestCase.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Authentication tests
    print("\nTesting Authentication...")
    print("-" * 70)
    suite = TestCase.TestLoader().loadTestsFromTestCase(MeetingNoteAuthenticationTests)
    runner = TestCase.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n" + "="*70)
    print("TEST SUITE COMPLETE")
    print("="*70 + "\n")


if __name__ == '__main__':
    run_all_tests()
