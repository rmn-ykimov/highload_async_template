import pytest
from decimal import Decimal
from strawberry import Schema
from assignments.models import Assignment
from assignments.schema import schema
from assignments.tasks import task_execute


CREATE_ASSIGNMENT_MUTATION = """
mutation CreateAssignment($firstTerm: String!, $secondTerm: String!) {
    createAssignment(firstTerm: $firstTerm, secondTerm: $secondTerm) {
        id
        status
        firstTerm
        secondTerm
        sum
    }
}
"""

ASSIGNMENTS_QUERY = """
query {
    assignments {
        id
        status
        firstTerm
        sum
    }
}
"""

ASSIGNMENT_BY_ID_QUERY = """
query GetAssignment($id: ID!) {
    assignment(id: $id) {
        id
        status
        firstTerm
        secondTerm
        sum
        errorMessage
    }
}
"""


@pytest.mark.django_db
class TestGraphQLMutation:

    def test_create_assignment_mutation(self):
        """Mutation creates an Assignment with PENDING status and null sum"""
        result = schema.execute_sync(
            CREATE_ASSIGNMENT_MUTATION,
            variable_values={"firstTerm": "10.50", "secondTerm": "20.50"},
        )

        assert result.errors is None
        data = result.data["createAssignment"]
        assert data["status"] == "PENDING"
        assert data["firstTerm"] == "10.50"
        assert data["secondTerm"] == "20.50"
        assert data["sum"] is None
        assert Assignment.objects.count() == 1

    def test_create_assignment_invalid_decimal(self):
        """Mutation raises error when non-numeric value is provided"""
        result = schema.execute_sync(
            CREATE_ASSIGNMENT_MUTATION,
            variable_values={"firstTerm": "not-a-number", "secondTerm": "20.50"},
        )

        assert result.errors is not None
        assert Assignment.objects.count() == 0

    def test_create_assignment_status_after_task_execution(self):
        """After running Celery task synchronously, status becomes COMPLETED"""
        result = schema.execute_sync(
            CREATE_ASSIGNMENT_MUTATION,
            variable_values={"firstTerm": "10.50", "secondTerm": "20.50"},
        )
        assert result.errors is None

        assignment_id = result.data["createAssignment"]["id"]

        # Run Celery task synchronously (bypass the broker in tests)
        task_execute({"db_id": int(assignment_id)})

        # Query the assignment to check final state
        query_result = schema.execute_sync(
            ASSIGNMENT_BY_ID_QUERY,
            variable_values={"id": assignment_id},
        )

        assert query_result.errors is None
        data = query_result.data["assignment"]
        assert data["status"] == "COMPLETED"
        assert data["sum"] == "31.00"
        assert data["errorMessage"] is None


@pytest.mark.django_db
class TestGraphQLQuery:

    def test_assignments_query_returns_all(self):
        """Query returns all existing assignments"""
        Assignment.objects.create(
            first_term=Decimal("10.50"),
            second_term=Decimal("20.50"),
            status=Assignment.StatusChoices.COMPLETED,
            sum=Decimal("31.00"),
        )
        Assignment.objects.create(
            first_term=Decimal("5.00"),
            second_term=Decimal("5.00"),
            status=Assignment.StatusChoices.PENDING,
        )

        result = schema.execute_sync(ASSIGNMENTS_QUERY)

        assert result.errors is None
        assert len(result.data["assignments"]) == 2

    def test_assignments_query_empty(self):
        """Query returns empty list when no assignments exist"""
        result = schema.execute_sync(ASSIGNMENTS_QUERY)

        assert result.errors is None
        assert result.data["assignments"] == []

    def test_assignment_by_id_found(self):
        """Query returns correct assignment by id"""
        assignment = Assignment.objects.create(
            first_term=Decimal("15.00"),
            second_term=Decimal("10.00"),
            status=Assignment.StatusChoices.COMPLETED,
            sum=Decimal("25.00"),
        )

        result = schema.execute_sync(
            ASSIGNMENT_BY_ID_QUERY,
            variable_values={"id": str(assignment.id)},
        )

        assert result.errors is None
        data = result.data["assignment"]
        assert data["status"] == "COMPLETED"
        assert data["sum"] == "25.00"
        assert data["firstTerm"] == "15.00"

    def test_assignment_by_id_not_found(self):
        """Query returns null for non-existing id"""
        result = schema.execute_sync(
            ASSIGNMENT_BY_ID_QUERY,
            variable_values={"id": "99999"},
        )

        assert result.errors is None
        assert result.data["assignment"] is None
