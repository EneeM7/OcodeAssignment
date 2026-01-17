
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from app.core.config import settings
from app.services.retrieval import retrieve_documents
import os

class GenerationService:
    def __init__(self):
        # Initialize Groq LLM
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is not set")
            
        self.llm = ChatGroq(
            temperature=0,
            groq_api_key=settings.GROQ_API_KEY,
            model_name="openai/gpt-oss-120b" # Or any other supported model
        )
        self.tools = [retrieve_documents]
        self.llm_with_tools = self.llm.bind_tools(self.tools)

    async def generate_response(self, query: str):
        # Stronger system prompt: instruct the model to explicitly respond
        # with the exact phrase "I don't know about this" when no
        # relevant information is found in the provided documents.
        messages = [
            SystemMessage(content=(
                "You are a helpful assistant. Use the 'retrieve_documents' tool to find information "
                "from the uploaded documents to answer the user's question. If the information is not "
                "found in the documents, DO NOT HALLUCINATE — instead respond exactly with: \"I don't know about this\". "
                "If you can answer from the documents, give the answer and cite sources when available."
            )),
            HumanMessage(content=query)
        ]
        
        print(f"Invoking model with query: {query}")
        # Invoke the model
        response = self.llm_with_tools.invoke(messages)
        print(f"Initial model response: {response}")
        
        # If the model wants to call a tool
        if response.tool_calls:
            print(f"Tool calls detected: {response.tool_calls}")
            # For simplicity in this non-agentic loop, we'll just handle one tool call
            # In a full LangGraph setup, this would be a loop
            messages.append(response)
            for tool_call in response.tool_calls:
                if tool_call["name"] == "retrieve_documents":
                    # Call the retrieval tool. If it reports no results,
                    # return the explicit fallback phrase.
                    tool_result = retrieve_documents.invoke(tool_call)
                    print(f"Tool result: {tool_result}")
                    if not tool_result or "No relevant documents found" in str(tool_result):
                        return "I don't know about this"
                    messages.append(tool_result)

            # Get final response
            final_response = self.llm_with_tools.invoke(messages)
            print(f"Final model response: {final_response}")
            final_content = getattr(final_response, 'content', '') or ''
            if not final_content or final_content.strip() == "":
                return "I don't know about this"
            return final_content
        
        # No tool calls — check content and return fallback if empty.
        resp_content = getattr(response, 'content', '') or ''
        if not resp_content or resp_content.strip() == "":
            return "I don't know about this"
        return resp_content

generation_service = GenerationService()
