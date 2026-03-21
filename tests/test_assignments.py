from decimal import Decimal

import pytest
from assignments.models import Assignment
from assignments.tasks import task_execute
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
class TestAssignmentAPI:
    
    def test_create_assignment(self, api_client, assignment_data):
        """Test creating Assignment via API"""
        url = reverse('assignments-list')
        response = api_client.post(url, assignment_data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Assignment.objects.count() == 1
        assignment = Assignment.objects.first()
        assert assignment.first_term == Decimal('10.50')
        assert assignment.second_term == Decimal('20.50')
        assert assignment.sum is None  # sum not calculated yet
        assert assignment.status == Assignment.StatusChoices.PENDING

    def test_get_assignment(self, api_client, assignment_data):
        """Test getting Assignment via API"""
        # Create Assignment directly
        assignment = Assignment.objects.create(
            first_term=Decimal('10.50'),
            second_term=Decimal('20.50'),
            sum=Decimal('31.00'),
            status=Assignment.StatusChoices.COMPLETED
        )
        
        url = reverse('assignments-detail', args=[assignment.id])
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['first_term'] == '10.50'
        assert response.data['second_term'] == '20.50'
        assert response.data['sum'] == '31.00'
        assert response.data['status'] == 'COMPLETED'

    def test_invalid_data(self, api_client):
        """Test input data validation"""
        url = reverse('assignments-list')
        invalid_data = {
            "first_term": "invalid",
            "second_term": "20.50"
        }
        response = api_client.post(url, invalid_data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    @pytest.mark.django_db
    def test_task_execute(self, assignment_data):
        """Test Celery task execution"""
        # Create Assignment
        assignment = Assignment.objects.create(
            first_term=Decimal('10.50'),
            second_term=Decimal('20.50')
        )
        
        # Execute task
        job_params = {"db_id": assignment.id}
        task_execute(job_params)
        
        # Check result
        assignment.refresh_from_db()
        assert assignment.sum == Decimal('31.00')
        assert assignment.status == Assignment.StatusChoices.COMPLETED

    def test_list_assignments(self, api_client):
        """Test getting list of Assignments"""
        # Create multiple Assignments
        Assignment.objects.create(
            first_term=Decimal('10.50'),
            second_term=Decimal('20.50'),
            sum=Decimal('31.00')
        )
        Assignment.objects.create(
            first_term=Decimal('15.50'),
            second_term=Decimal('25.50'),
            sum=Decimal('41.00')
        )
        
        url = reverse('assignments-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2


@pytest.mark.django_db
class TestAssignmentModel:
    
    def test_assignment_creation(self):
        """Test Assignment model creation"""
        assignment = Assignment.objects.create(
            first_term=Decimal('10.50'),
            second_term=Decimal('20.50')
        )
        assert isinstance(assignment, Assignment)
        assert assignment.first_term == Decimal('10.50')
        assert assignment.second_term == Decimal('20.50')
        assert assignment.sum is None
        assert assignment.status == Assignment.StatusChoices.PENDING

    def test_assignment_string_representation(self):
        """Test model string representation"""
        assignment = Assignment.objects.create(
            first_term=Decimal('10.50'),
            second_term=Decimal('20.50'),
            sum=Decimal('31.00'),
            status=Assignment.StatusChoices.COMPLETED
        )
        assert str(assignment) == f"Assignment {assignment.id} - COMPLETED"
