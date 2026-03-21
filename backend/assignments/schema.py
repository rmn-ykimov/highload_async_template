import strawberry
from typing import List, Optional
from django.db import transaction
from decimal import Decimal
from assignments.models import Assignment
from assignments.tasks import task_execute


@strawberry.type
class AssignmentType:
    id: strawberry.ID
    first_term: str
    second_term: str
    sum: Optional[str]
    status: str
    error_message: Optional[str]
    created_at: str
    updated_at: str


def map_assignment(a: Assignment) -> AssignmentType:
    return AssignmentType(
        id=strawberry.ID(str(a.id)),
        first_term=str(a.first_term),
        second_term=str(a.second_term),
        sum=str(a.sum) if a.sum is not None else None,
        status=str(a.status),
        error_message=str(a.error_message) if a.error_message else None,
        created_at=str(a.created_at),
        updated_at=str(a.updated_at),
    )


@strawberry.type
class Query:
    @strawberry.field
    def assignments(self) -> List[AssignmentType]:
        return [map_assignment(a) for a in Assignment.objects.all()]
    
    @strawberry.field
    def assignment(self, id: strawberry.ID) -> Optional[AssignmentType]:
        a = Assignment.objects.filter(id=id).first()
        return map_assignment(a) if a else None


@strawberry.type
class Mutation:
    @strawberry.mutation
    def create_assignment(self, first_term: str, second_term: str) -> AssignmentType:
        try:
            with transaction.atomic():
                assignment = Assignment.objects.create(
                    first_term=Decimal(first_term), 
                    second_term=Decimal(second_term)
                )
                
                job_params = {"db_id": assignment.id}
                transaction.on_commit(lambda: task_execute.delay(job_params))
                
                return map_assignment(assignment)
                
        except Exception as e:
            raise Exception(f"Failed to create assignment: {str(e)}")


schema = strawberry.Schema(query=Query, mutation=Mutation)
