"""D1: the lab's four behaviours; every other message, and every cancel, is the TCK executor's."""

import asyncio

from a2a.helpers.proto_helpers import new_task_from_user_message
from a2a.server.agent_execution.agent_executor import AgentExecutor
from a2a.server.agent_execution.context import RequestContext
from a2a.server.events.event_queue import EventQueue
from a2a.server.tasks.task_updater import TaskUpdater
from a2a.types import Part, TaskState

PREFIX = "lab-"


class LabExecutor(AgentExecutor):
    """D1: a `messageId` that starts with `lab-` picks a behaviour, message by message."""

    def __init__(self, tck: AgentExecutor) -> None:
        self.tck = tck

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        message = context.message
        task_id, context_id = context.task_id, context.context_id
        if (
            message is None
            or task_id is None
            or context_id is None
            or not message.message_id.startswith(PREFIX)
        ):
            await self.tck.execute(context, event_queue)
            return

        updater = TaskUpdater(event_queue, task_id, context_id)
        message_id = message.message_id

        if message_id.startswith("lab-message"):
            answer = updater.new_agent_message(
                [Part(text="A direct answer, with no task.")]
            )
            # The helper names a task that does not exist.
            answer.ClearField("task_id")
            await event_queue.enqueue_event(answer)
            return

        if message_id.startswith("lab-work"):
            if context.current_task is None:
                # Born WORKING: after SUBMITTED, the next GetTask would race the agent.
                task = new_task_from_user_message(message)
                task.status.state = TaskState.TASK_STATE_WORKING
                task.status.timestamp.GetCurrentTime()
                await event_queue.enqueue_event(task)
            else:
                await updater.start_work()
            # Nothing sets the event: the SDK cancels the wait.
            await asyncio.Event().wait()
            return

        if context.current_task is None:
            await event_queue.enqueue_event(new_task_from_user_message(message))

        if message_id.startswith("lab-ask"):
            question = updater.new_agent_message([Part(text="Which city?")])
            await updater.requires_input(question)
        elif message_id.startswith("lab-reject"):
            reason = updater.new_agent_message([Part(text="I will not do this.")])
            await updater.reject(reason)
        else:
            names = "lab-message, lab-ask, lab-reject or lab-work"
            why = updater.new_agent_message(
                [Part(text=f"Unknown lab prefix. Use {names}.")]
            )
            await updater.failed(why)

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        await self.tck.cancel(context, event_queue)
