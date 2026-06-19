import logging
from typing import Dict, Any
from app.agents.contracts import AgentContract
from app.agents.state import AgentState
from app.agents.planner import QueryPlan, QueryPlanValidator, PlannerValidationError

logger = logging.getLogger(__name__)


class QueryValidationAgent(AgentContract):
    """
    Query Validation Agent that validates structured JSON query plans
    to ensure database security boundaries and parameter integrity.
    """

    @property
    def name(self) -> str:
        return "query_validation_agent"

    def validate_plan(self, plan: QueryPlan) -> None:
        """
        Validates the QueryPlan structure and parameter contents.
        Raises PlannerValidationError if any validation check fails.
        """
        logger.info("Executing QueryValidationAgent checks for query: '%s'", plan.original_question)
        QueryPlanValidator.validate(plan)

    async def call(self, state: AgentState) -> Dict[str, Any]:
        """
        Integrates validation checking within the LangGraph flow if required.
        """
        logger.info("LangGraph Node: query_validation")
        errors = []
        
        # Extract query plan from state if present
        query_plan_dict = state.get("query_plan")
        if not query_plan_dict:
            return {"errors": ["No query plan found in state to validate."], "current_step": "query_validation"}
            
        try:
            # Reconstruct model and validate
            plan = QueryPlan(**query_plan_dict)
            self.validate_plan(plan)
            return {
                "query_plan_validated": True,
                "current_step": "query_validation"
            }
        except PlannerValidationError as pve:
            logger.error("Query validation error: %s", str(pve))
            return {
                "query_plan_validated": False,
                "errors": [f"Validation failed: {str(pve)}"],
                "current_step": "query_validation"
            }
        except Exception as e:
            logger.error("System error during query validation: %s", str(e))
            return {
                "query_plan_validated": False,
                "errors": [f"System validation failure: {str(e)}"],
                "current_step": "query_validation"
            }
