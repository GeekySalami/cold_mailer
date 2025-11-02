from google.adk.agents.llm_agent import LlmAgent 
from google.adk import Agent
from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner
from google.genai import types # For creating message Content/Parts
from google.adk.tools import google_search
import dotenv
import asyncio
import warnings
import requests

dotenv.load_dotenv()  # Load environment variables from .env file

AGENT_MODEL = 'gemini-2.5-flash' 



def check_link_status(url: str) -> str:
    """
    Visits a URL and checks its HTTP status code to see if it's active.

    Args:
        url: The URL to check.

    Returns:
        A string indicating if the link is 'Valid' or 'Broken'.
    """
    try:
        response = requests.head(url, allow_redirects=True, timeout=5)
        # Check for successful status codes (2xx or 3xx)
        if response.status_code < 400:
            return "Valid"
        else:
            return "Broken (Not Found)"
    except requests.RequestException:
        # Handles connection errors, timeouts, etc.
        return "Broken (Connection Error)"

research_agent = None

try: 
    research_agent = Agent(
        name="ResearchAgent",
        model=AGENT_MODEL,
        description="An agent that can perform web searches to gather information.",
        instruction="You are an expert recruitment assistant. Your primary goal is to find relevant job postings on the internet based on user-provided criteria."
                    "Your workflow is as follows:"
    "1. Greet the user and ask for the specific criteria for the job search. This should"
    "   include the job title, desired location(s), and key skills or technologies."
    "2. Once you have the criteria, use the Google Search tool to find matching job postings."
    "   Be specific in your search queries (e.g., 'Software Engineer jobs in San Francisco with Python and AWS')."
    "3. Analyze the search results and identify 10 of the most relevant job openings."
    "4. Make sure the job openings are very recent (posted within the last 14 days) and links to the pages are valid using 'check_link_status'."
    "5. Prioritize job postings from reputable sources such as LinkedIn, Indeed, Glassdoor, and company career pages."
    "6. Present your findings to the user as a clear, numbered list. For each job, provide:"
    "   - Job Title"
    "   - Company"
    "   - Location"
    "   - A brief summary of the role (if available)"
    "   - The direct link to the job posting (if you can find it).",
        tools=[google_search, check_link_status],
    )
    print(f"Research Agent '{research_agent.name}' created using model '{AGENT_MODEL}'.")

except Exception as e:
    print(f"Error creating Research Agent: {e}")
    research_agent = None
























################################################ TEST ###########################################################
# Add this code after your existing agent creation block

async def call_agent_async(query: str, runner, user_id, session_id):
  """Sends a query to the agent and prints the final response."""
  print(f"\n>>> User Query: {query}")

  # Prepare the user's message in ADK format
  content = types.Content(role='user', parts=[types.Part(text=query)])

  final_response_text = "Agent did not produce a final response." # Default

  # Key Concept: run_async executes the agent logic and yields Events.
  # We iterate through events to find the final answer.
  async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
      # You can uncomment the line below to see *all* events during execution
      # print(f"  [Event] Author: {event.author}, Type: {type(event).__name__}, Final: {event.is_final_response()}, Content: {event.content}")

      # Key Concept: is_final_response() marks the concluding message for the turn.
      if event.is_final_response():
          if event.content and event.content.parts:
             # Assuming text response in the first part
             final_response_text = event.content.parts[0].text
          elif event.actions and event.actions.escalate: # Handle potential errors/escalations
             final_response_text = f"Agent escalated: {event.error_message or 'No specific message.'}"
          # Add more checks here if needed (e.g., specific error codes)
          break # Stop processing events once the final response is found

  print(f"<<< Agent Response: {final_response_text}")


if research_agent:
    # 1. Initialize a Runner and a SessionService
    # The Runner executes the agent, and the SessionService keeps track of the conversation history.
    async def test():

        APP_NAME = "test"
        USER_ID = "test_user"
        SESSION_ID = "test_session"
        session_service = InMemorySessionService()

        session = await session_service.create_session(app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID)
        runner = Runner(agent=research_agent, app_name = APP_NAME, session_service=session_service)

        print("\n--- Starting a new chat with the Research Agent ---")
        print("--- Type 'quit' to end the session. ---")

        # 2. Start an interactive chat loop
        while True:
            # Get input from the user
            user_prompt = input("\nYou: ")
            if user_prompt.lower() == 'quit':
                print("Ending chat session. Goodbye!")
                break

            # 3. Call the runner's chat method with the user's prompt
            # The runner will get a response from the agent, executing tools if necessary.
            agent_response_stream = await call_agent_async( 
            user_prompt,
            runner=runner,
            user_id=USER_ID,
            session_id=SESSION_ID
           )

            # 4. Print the agent's response as it streams in
            # print("Agent: ", end="")
            # for chunk in agent_response_stream:
            #     if chunk.text:
            #         print(chunk.text, end="", flush=True)
            # print("\n") # Newline after the full response
        
    asyncio.run(test())