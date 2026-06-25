import json
import re
from typing import List, Dict, Any, Tuple
from utils.logger import logger

class Agent:
    def __init__(self, name: str, role: str, system_prompt: str, provider):
        self.name = name
        self.role = role
        self.system_prompt = system_prompt
        self.provider = provider

    def run(self, prompt: str, history: List[Dict[str, str]] = None) -> str:
        if history is None:
            history = []
        try:
            return self.provider.generate_response(prompt, self.system_prompt, history)
        except Exception as e:
            logger.error(f"[{self.name}] Error: {e}", exc_info=True)
            return f"Error from {self.name}: {str(e)}"


class MultiAgentSystem:
    def __init__(self, provider):
        self.provider = provider
        
        self.planner = Agent(
            name="Planner",
            role="Task Planner",
            system_prompt="""You are the Planner Agent. Your job is to analyze the user's request and determine the workflow.
Determine which specialized agent is needed: 'coding', 'debug', 'documentation', 'automation', 'research', or 'general'.
Output ONLY a JSON block like:
{"agent": "coding", "plan": "Write a python script to do X."}
Do not output anything else.
""",
            provider=self.provider
        )
        
        self.coding_agent = Agent(
            name="Coding",
            role="Software Engineer",
            system_prompt="You are an expert Coding Agent. Write, refactor, and generate production-ready code based on the Planner's plan.",
            provider=self.provider
        )
        
        self.debug_agent = Agent(
            name="Debug",
            role="Bug Fixer",
            system_prompt="You are a Debug Agent. Analyze code, find bugs, and provide corrected code and explanations.",
            provider=self.provider
        )
        
        self.doc_agent = Agent(
            name="Documentation",
            role="Technical Writer",
            system_prompt="You are a Documentation Agent. Write clear, comprehensive documentation, docstrings, and READMEs.",
            provider=self.provider
        )
        
        self.research_agent = Agent(
            name="Research",
            role="Researcher",
            system_prompt="You are a Research Agent. Your job is to gather context, analyze facts from the Knowledge Base, and provide a comprehensive research summary.",
            provider=self.provider
        )
        
        self.automation_agent = Agent(
            name="Automation",
            role="Desktop Automation Expert",
            system_prompt="You are an Automation Agent. Generate desktop action tags to perform system tasks, like [ACTION: {\"action\": \"open_url\", \"url\": \"https://google.com\"}].",
            provider=self.provider
        )
        
        self.general_agent = Agent(
            name="General",
            role="Assistant",
            system_prompt="You are a friendly General AI assistant. Answer conversational queries.",
            provider=self.provider
        )
        
        self.reviewer_agent = Agent(
            name="Reviewer",
            role="Code Reviewer & Validator",
            system_prompt="You are the Validator/Reviewer Agent. Review the specialized agent's response for completeness, accuracy, and format. Provide the Final Answer. Do not strip [ACTION: ...] tags if they exist. Ensure the response is ready for the user.",
            provider=self.provider
        )

    def process_request(self, user_prompt: str, base_system_prompt: str, history: List[Dict[str, str]]) -> str:
        # Step 1: Planner
        planner_prompt = f"User Request: {user_prompt}\nDetermine the right agent and plan."
        planner_response = self.planner.run(planner_prompt, [])
        
        # Parse planner response
        agent_choice = "general"
        plan = user_prompt
        try:
            match = re.search(r'\{.*?\}', planner_response, re.DOTALL)
            if match:
                data = json.loads(match.group(0))
                agent_choice = data.get("agent", "general").lower()
                plan = data.get("plan", user_prompt)
            else:
                logger.warning("Planner failed to output JSON. Defaulting to general.")
        except Exception as e:
            logger.error(f"Planner parsing error: {e}")
            
        logger.info(f"MAS Workflow: Planner chose -> {agent_choice}")
        
        # Step 2: Specialized Agent
        agent_map = {
            "coding": self.coding_agent,
            "debug": self.debug_agent,
            "documentation": self.doc_agent,
            "automation": self.automation_agent,
            "research": self.research_agent,
            "general": self.general_agent
        }
        
        specialized_agent = agent_map.get(agent_choice, self.general_agent)
        
        # Inject the base_system_prompt into the specialized agent to retain personality and memory
        combined_system = f"{base_system_prompt}\n\n[YOUR ROLE]\n{specialized_agent.system_prompt}"
        
        orig_sys = specialized_agent.system_prompt
        specialized_agent.system_prompt = combined_system
        
        specialized_prompt = f"Plan to execute: {plan}\nOriginal Request: {user_prompt}"
        specialized_response = specialized_agent.run(specialized_prompt, history)
        
        specialized_agent.system_prompt = orig_sys
        
        # Step 3: Validator/Reviewer
        validation_prompt = f"""Review the following response from the {specialized_agent.name} agent.
Ensure it meets the user's needs: '{user_prompt}'. 
If it is code, ensure it is production-ready.
If it has [ACTION: ...] tags, KEEP them intact!
Output the finalized response that will be shown directly to the user. Do not add any conversational filler like 'Here is the response'.

Agent Response:
{specialized_response}
"""
        final_response = self.reviewer_agent.run(validation_prompt, [])
        return final_response
