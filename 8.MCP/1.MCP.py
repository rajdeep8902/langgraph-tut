from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph.message import add_messages
from dotenv import load_dotenv
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.tools import tool
from langchain_tavily import TavilySearch
import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient
import json
from datetime import date

load_dotenv()

llm = ChatGroq(model='openai/gpt-oss-120b')

SERVERS = {
    "math": {
        "transport": "stdio",
        "command": "C:/Python312/Scripts/uv.exe",
        "args": [
            "--directory", "C:/Users/RAJDEEP/Desktop/mcp-math-server",
            "run",
            "fastmcp",
            "run",
            "C:/Users/RAJDEEP/Desktop/mcp-math-server/main.py"
        ]
    },
    "expense": {
        "transport": "streamable_http",
        "url": "https://due-tomato-amphibian.fastmcp.app/mcp"
    }
}

client = MultiServerMCPClient(SERVERS)

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    
async def build_graph():
    tools = await client.get_tools()
    print(tools)
    
    llm_with_tools = llm.bind_tools(tools)
    
    def to_text(content):
        if isinstance(content, str):
            return content or "No results."
        if not content:
            return "No results."
        return "\n".join(
            block["text"] if isinstance(block, dict) and "text" in block
            else json.dumps(block, default=str)
            for block in content
        )

    async def chat_node(state: ChatState):
        '''LLM node that may answer or request a tool call'''
        system = SystemMessage(content=(
            f"Today is {date.today().isoformat()}. "
            "If the user asks for all expenses, use start_date 2000-01-01 and end_date today."
        ))
        messages = [
            m.model_copy(update={"content": to_text(m.content)})
            if isinstance(m, ToolMessage) else m
            for m in state['messages']
        ]
        response = await llm_with_tools.ainvoke([system] + messages)
        return {'messages': [response]}
    
    tool_node = ToolNode(tools)
    
    graph = StateGraph(ChatState)
    graph.add_node('chat_node', chat_node)
    graph.add_node('tools', tool_node)

    graph.add_edge(START, 'chat_node')
    graph.add_conditional_edges('chat_node', tools_condition)
    graph.add_edge('tools','chat_node')

    chatbot = graph.compile()
    return chatbot

async def main():
    chatbot = await build_graph()
    
    output = await chatbot.ainvoke({'messages': [HumanMessage(content='list all my expenses')]})
    print(output['messages'][-1].content)
    
if __name__ == '__main__':
    asyncio.run(main())