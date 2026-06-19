from abc import ABC, abstractmethod
from typing import Dict, Any
from app.agents.state import AgentState


class AgentContract(ABC):
    """
    Abstract contract defining the protocol for all diagnostic agent nodes.
    Each agent implements this contract to integrate into the LangGraph state flow.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """
        Returns the unique node identifier name of this agent in the graph.
        """
        pass

    @abstractmethod
    async def call(self, state: AgentState) -> Dict[str, Any]:
        """
        Executes the agent logic.
        
        Args:
            state: The current read-only snapshot of the shared AgentState.
            
        Returns:
            A dictionary containing state updates to be merged back into the AgentState.
        """
        pass
