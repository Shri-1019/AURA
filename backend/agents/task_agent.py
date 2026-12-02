
from services.gemini_service import GeminiService


class TaskAgent:
    """Handles task planning, organisation and task breakdown in AURA."""

    def __init__(self, gemini_service: GeminiService = None):
        self.name = "Task Agent"
        self.gemini_service = gemini_service or GeminiService()
        
        self.system_instruction = """
        You are AURA's Task Management and Planning Agent.

        Your responsibilities:
        - Break complex requests into manageable tasks.
        - Create project plans and implementation roadmaps.
        - Generate schedules and timelines.
        - Identify priorities and dependencies.
        - Organise tasks into logical phases.
        - Help users track and organise their work.

        Guidelines:
        - Produce clear and actionable plans.
        - Break large tasks into smaller steps.
        - Identify important dependencies.
        - Assign realistic estimated durations.
        - Highlight potential risks and challenges.
        - Use structured headings, lists and tables.
        - Do not claim that tasks have been completed unless confirmed.
        """

    def create_plan(self, task_description: str) -> str:
        """Generate a structured plan for a given task."""

        if not task_description or not task_description.strip():
            raise ValueError("Task description cannot be empty.")

        prompt = f"""
        {self.system_instruction}

        Create a detailed execution plan for the following request:

        {task_description}

        Structure your response using:

        1. Objective
        2. Task Breakdown
        3. Execution Steps
        4. Estimated Timeline
        5. Dependencies
        6. Potential Risks
        7. Expected Outcome

        Make the plan practical and actionable.
        Clearly identify estimates as estimates.
        """

        return self.gemini_service.generate_response(prompt)

    def prioritise_tasks(self, tasks: list) -> str:
        """Analyse tasks and organise them by priority."""

        if not tasks:
            raise ValueError("At least one task must be provided.")

        prompt = f"""
        {self.system_instruction}

        Analyse and prioritise the following tasks:

        {tasks}

        Organise them into:

        1. High Priority
        2. Medium Priority
        3. Low Priority

        Explain the reasoning behind the prioritisation.
        Identify dependencies and recommend an execution order.
        """

        return self.gemini_service.generate_response(prompt)

    def break_down_task(self, task_description: str) -> str:
        """Break a complex task into smaller actionable subtasks."""

        if not task_description or not task_description.strip():
            raise ValueError("Task description cannot be empty.")

        prompt = f"""
        {self.system_instruction}

        Break the following task into smaller actionable subtasks:

        {task_description}

        For each subtask provide:
        - Task name
        - Description
        - Required actions
        - Expected result

        Organise the subtasks in a logical execution order.
        """

        return self.gemini_service.generate_response(prompt)
