

from titan.memory_store import MemoryStore
from titan.task_tracker import TaskTracker
from titan.checkpoint import CheckpointStore
from titan.goal_manager import GoalManager
from titan.failure_detector import FailureDetector
from titan.retry_controller import RetryController
from titan.idempotency_store import IdempotencyStore
from titan.recovery_controller import RecoveryController


class ReliabilityCoordinator:

    def __init__(
        self,
        memory_store=None,
        task_tracker=None,
        checkpoint_store=None,
        goal_manager=None,
        failure_detector=None,
        retry_controller=None,
        idempotency_store=None,
        recovery_controller=None
    ):

        self.memory_store = memory_store or MemoryStore()
        self.task_tracker = task_tracker or TaskTracker()
        self.checkpoint_store = checkpoint_store or CheckpointStore()
        self.goal_manager = goal_manager or GoalManager()
        self.failure_detector = failure_detector or FailureDetector()
        self.retry_controller = retry_controller or RetryController()
        self.idempotency_store = idempotency_store or IdempotencyStore()

        # Connect all shared components to recovery
        self.recovery_controller = recovery_controller or RecoveryController(
            checkpoint_store=self.checkpoint_store,
            failure_detector=self.failure_detector,
            retry_controller=self.retry_controller,
            idempotency_store=self.idempotency_store
        )

    # MEMORY MANAGEMENT

    def save_execution_memory(self, instruction, constraints):
        return self.memory_store.save_memory(
            instruction,
            constraints
        )

    def get_execution_memory(self):
        return self.memory_store.get_memory()

    # TASK MANAGEMENT

    def create_task(self, name, description="", dependencies=None):
        return self.task_tracker.create_task(
            name,
            description,
            dependencies
        )

    def get_task(self, task_id):
        return self.task_tracker.get_task(task_id)

    def update_task_status(self, task_id, status):
        return self.task_tracker.update_status(
            task_id,
            status
        )

    # CHECKPOINT MANAGEMENT

    def save_execution_checkpoint(self, execution_id, state):
        return self.checkpoint_store.save_checkpoint(
            execution_id,
            state
        )

    def load_execution_checkpoint(self, execution_id):
        return self.checkpoint_store.load_checkpoint(
            execution_id
        )

    # GOAL MANAGEMENT

    def create_execution_goal(self, instruction, constraints=None):
        return self.goal_manager.create_goal(
            instruction,
            constraints
        )

    def get_execution_goal(self, goal_id):
        return self.goal_manager.get_goal(goal_id)

    # IDEMPOTENCY MANAGEMENT

    def start_operation(self, operation_id, details=None):
        return self.idempotency_store.start_operation(
            operation_id,
            details
        )

    def update_operation_status(self, operation_id, status):
        return self.idempotency_store.update_status(
            operation_id,
            status
        )

    def can_execute_operation(self, operation_id):
        return self.idempotency_store.can_execute(
            operation_id
        )

    # FAILURE RECOVERY

    def recover_execution(
        self,
        execution_id,
        error,
        attempt=1,
        operation_id=None
    ):
        return self.recovery_controller.recover(
            execution_id,
            error,
            attempt,
            operation_id
        )

