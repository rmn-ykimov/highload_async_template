import logging
import time

from celery import shared_task

from assignments.models import Assignment

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def task_execute(self, job_params):
    assignment_id = job_params["db_id"]
    logger.info(f"Starting task for Assignment ID {assignment_id}")

    try:
        assignment = Assignment.objects.get(pk=assignment_id)
        assignment.status = Assignment.StatusChoices.PROCESSING
        assignment.save(update_fields=["status", "updated_at"])

        logger.info(f"Processing Assignment {assignment_id}...")
        time.sleep(3)

        assignment.sum = assignment.first_term + assignment.second_term
        assignment.status = Assignment.StatusChoices.COMPLETED
        assignment.save(update_fields=["sum", "status", "updated_at"])

        logger.info(
            f"Successfully completed Assignment {assignment_id} with sum {assignment.sum}"
        )

    except Exception as exc:
        logger.exception(f"Task failed for Assignment {assignment_id}: {exc}")
        try:
            assignment = Assignment.objects.get(pk=assignment_id)
            assignment.status = Assignment.StatusChoices.FAILED
            assignment.error_message = str(exc)
            assignment.save(update_fields=["status", "error_message", "updated_at"])
        except Exception as inner_exc:
            logger.error(
                f"Failed to update error status for {assignment_id}: {inner_exc}"
            )

        raise self.retry(exc=exc, countdown=2**self.request.retries) from exc
