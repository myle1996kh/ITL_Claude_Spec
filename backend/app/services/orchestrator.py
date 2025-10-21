"""Agent orchestrator using LangGraph for conversation management"""

from typing import AsyncGenerator, Dict, List, Optional, Any
from uuid import UUID

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, create_react_agent
from sqlalchemy.ext.asyncio import AsyncSession
from typing_extensions import TypedDict

from app.models.agent import AgentConfig
from app.services.llm_factory import LLMFactory
from app.services.tool_loader import ToolLoader
from app.services.memory_service import MemoryService


class AgentState(TypedDict):
    """State for the agent graph"""
    messages: List[BaseMessage]
    tenant_id: str
    conversation_id: str
    next: str


class AgentOrchestrator:
    """Orchestrates agent execution using LangGraph state machine"""

    def __init__(
        self,
        db: AsyncSession,
        tenant_id: UUID,
        conversation_id: UUID,
        agent_config: AgentConfig,
    ):
        """
        Initialize agent orchestrator.

        Args:
            db: Database session
            tenant_id: Tenant ID
            conversation_id: Conversation ID
            agent_config: Agent configuration
        """
        self.db = db
        self.tenant_id = tenant_id
        self.conversation_id = conversation_id
        self.agent_config = agent_config
        self.memory_service = MemoryService(db, tenant_id, conversation_id)

    async def run(
        self, user_message: str, stream: bool = True
    ) -> AsyncGenerator[str, None]:
        """
        Run agent with user message and stream response.

        Args:
            user_message: User's input message
            stream: Whether to stream response tokens

        Yields:
            Response tokens
        """
        # Load LLM
        llm = await LLMFactory.create_chat_model(
            provider=self.agent_config.llm_provider,
            model=self.agent_config.llm_model,
            temperature=self.agent_config.temperature,
            max_tokens=self.agent_config.max_tokens,
            tenant_id=self.tenant_id,
            db=self.db,
            streaming=stream,
        )

        # Load tools
        tool_loader = ToolLoader(self.db, self.tenant_id)
        tools = await tool_loader.load_tools(self.agent_config.tool_ids)

        # Get conversation history
        history = await self.memory_service.get_message_history(limit=20)

        # Create prompt template
        prompt = ChatPromptTemplate.from_messages([
            ("system", self.agent_config.system_prompt),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])

        # Create agent with tools
        if tools:
            agent = create_openai_tools_agent(llm, tools, prompt)
            agent_executor = AgentExecutor(
                agent=agent,
                tools=tools,
                verbose=True,
                max_iterations=10,
                handle_parsing_errors=True,
            )
        else:
            # No tools - simple chat mode
            agent_executor = None

        # Add user message to memory
        user_msg = HumanMessage(content=user_message)
        await self.memory_service.add_message(user_msg)

        # Execute agent
        if agent_executor:
            # With tools
            response = await agent_executor.ainvoke({
                "input": user_message,
                "chat_history": history,
            })
            ai_response = response.get("output", "")
        else:
            # Simple chat without tools
            messages = history + [user_msg]
            if self.agent_config.system_prompt:
                messages.insert(0, SystemMessage(content=self.agent_config.system_prompt))

            if stream:
                # Stream response
                ai_response = ""
                async for chunk in llm.astream(messages):
                    content = chunk.content
                    if content:
                        ai_response += content
                        yield content
            else:
                # Non-streaming
                response = await llm.ainvoke(messages)
                ai_response = response.content
                yield ai_response

        # Save assistant response to memory
        from langchain_core.messages import AIMessage
        ai_msg = AIMessage(content=ai_response)
        await self.memory_service.add_message(ai_msg)

        # If not streaming, return full response
        if not stream and agent_executor:
            yield ai_response

    async def run_with_langgraph(
        self, user_message: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Run agent using LangGraph state machine (advanced version).

        Args:
            user_message: User's input message

        Yields:
            State updates from the graph
        """
        # Load LLM
        llm = await LLMFactory.create_chat_model(
            provider=self.agent_config.llm_provider,
            model=self.agent_config.llm_model,
            temperature=self.agent_config.temperature,
            max_tokens=self.agent_config.max_tokens,
            tenant_id=self.tenant_id,
            db=self.db,
            streaming=True,
        )

        # Load tools
        tool_loader = ToolLoader(self.db, self.tenant_id)
        tools = await tool_loader.load_tools(self.agent_config.tool_ids)

        # Bind tools to LLM
        llm_with_tools = llm.bind_tools(tools) if tools else llm

        # Get conversation history
        history = await self.memory_service.get_message_history(limit=20)

        # Define graph nodes
        async def agent_node(state: AgentState):
            """Agent reasoning node"""
            messages = state["messages"]

            # Add system prompt if first message
            if not any(isinstance(m, SystemMessage) for m in messages):
                messages = [SystemMessage(content=self.agent_config.system_prompt)] + messages

            response = await llm_with_tools.ainvoke(messages)
            return {"messages": [response]}

        async def should_continue(state: AgentState) -> str:
            """Determine if we should continue to tools or end"""
            last_message = state["messages"][-1]

            # Check if there are tool calls
            if hasattr(last_message, "tool_calls") and last_message.tool_calls:
                return "tools"
            return "end"

        # Create graph
        workflow = StateGraph(AgentState)

        # Add nodes
        workflow.add_node("agent", agent_node)
        if tools:
            tool_node = ToolNode(tools)
            workflow.add_node("tools", tool_node)

        # Set entry point
        workflow.set_entry_point("agent")

        # Add edges
        workflow.add_conditional_edges(
            "agent",
            should_continue,
            {
                "tools": "tools",
                "end": END,
            }
        )

        if tools:
            workflow.add_edge("tools", "agent")

        # Compile graph
        app = workflow.compile()

        # Initial state
        user_msg = HumanMessage(content=user_message)
        initial_state = {
            "messages": history + [user_msg],
            "tenant_id": str(self.tenant_id),
            "conversation_id": str(self.conversation_id),
        }

        # Save user message
        await self.memory_service.add_message(user_msg)

        # Run graph
        final_response = None
        async for output in app.astream(initial_state):
            yield output

            # Track final response
            if "agent" in output:
                messages = output["agent"].get("messages", [])
                if messages:
                    final_response = messages[-1]

        # Save assistant response
        if final_response:
            await self.memory_service.add_message(final_response)
