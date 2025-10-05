# Project Documentation

## Overview

This project demonstrates a conversational AI agent integrated into a real-time audio session using LiveKit. A user connects via a web interface, and an AI agent joins the same session to interact with the user, typically for tasks like information gathering or interviews.

## Components

The system consists of four main parts:

1.  **React Frontend (User Interface):** 
    *   Runs in the user's web browser.
    *   Provides the UI for entering user identity and a room name.
    *   Requests an access token from the FastAPI backend.
    *   Uses the token to connect directly to the LiveKit service.
    *   Captures microphone audio and sends it to LiveKit.
    *   Renders audio received from LiveKit (e.g., the agent speaking).
    *   Displays basic participant/connection information.

2.  **FastAPI Backend (`app.py`):**
    *   A Python web server.
    *   **Primary Role:** Securely generates temporary LiveKit access tokens for frontend users.
    *   Listens for requests on the `/get-token` endpoint.
    *   Uses securely stored LiveKit API Key and Secret (from environment variables) to create tokens.
    *   Tokens grant specific users access to specific rooms for a limited time.
    *   Returns the generated token and the LiveKit server URL to the requesting frontend.
    *   **Crucially:** Does *not* interact directly with the agent or the real-time session.

3.  **LiveKit Agent (`agent.py`):**
    *   A Python worker process.
    *   **Primary Role:** Acts as the conversational AI.
    *   Connects to the LiveKit instance as a worker using API credentials.
    *   Waits to be assigned to rooms by the LiveKit agent framework.
    *   When assigned, joins the specific room.
    *   Uses LiveKit plugins for:
        *   Speech-to-Text (STT) (e.g., Deepgram)
        *   Language Model (LLM) (e.g., OpenAI GPT-4o)
        *   Text-to-Speech (TTS) (e.g., OpenAI, Cartesia)
    *   Manages the conversation flow and state (e.g., switching between `GreeterAgent` and `FormFillerAgent`).
    *   Interacts with the user by receiving/sending audio streams via LiveKit.

4.  **LiveKit Cloud/Server:**
    *   The central real-time communication infrastructure.
    *   Manages WebSocket connections for users and agents.
    *   Routes audio streams between participants.
    *   Handles authentication using tokens.
    *   Includes the agent framework which manages worker assignment and job distribution.

## Connection Workflow

1.  **User Opens Frontend:** Loads the React app.
2.  **User Enters Details:** Provides an identity and desired room name in the form.
3.  **Frontend Requests Token:** Sends the identity and room name to the `/get-token` endpoint of `app.py`.
4.  **`app.py` Generates Token:** Creates a unique, short-lived token granting the user access to the specified room, using server-side API keys.
5.  **`app.py` Returns Token:** Sends the token and LiveKit URL back to the frontend.
6.  **Frontend Connects to LiveKit:** Uses the received token and URL to establish a direct WebSocket connection to the LiveKit Server/Cloud via the `<LiveKitRoom>` component, joining the specified room.
7.  **Agent Worker Assigned:** The LiveKit infrastructure detects the user joining the room and assigns an available agent worker (`agent.py` process) to handle that room.
8.  **Agent Joins Room:** The assigned `agent.py` worker connects to the same room.
9.  **Interaction Begins:** The agent (starting with `GreeterAgent`) sends audio, the user hears it. The user speaks, the agent receives the audio, processes it (STT -> LLM -> TTS), and responds.

## Key Principles

*   **Separation of Concerns:** The frontend handles UI, the backend handles secure token generation, and the agent handles AI logic.
*   **Security:** API keys are kept server-side (in `app.py` and `agent.py` environments), never exposed to the frontend. Frontend users get temporary, scoped tokens.
*   **Real-time Communication:** All audio and agent interaction flows through the LiveKit infrastructure.
*   **Agent Framework:** The `livekit-agents` library and framework handle the complexities of worker connection, job assignment, and room context management for the agent process.

## Running the Project

To run this project, you'll need to start three components: the FastAPI backend, the LiveKit agent, and the React frontend. Make sure you have set up the required environment variables before running the application.

# Activate lk_env environment in the LIVEKIT folder.

# Start the server
```
python app.py
```
OR
```
uvicorn app:app --reload --host 0.0.0.0 --port 8000 
```

The server will be accessible at http://localhost:8000.

### Running the LiveKit Agent

Navigate to the agent directory and run:

```bash
# Start the agent with the appropriate agent script
python agent.py
```

This will start the agent process which connects to LiveKit and waits for room assignments.

### Running the React Frontend

Navigate to the frontend directory and run:

```bash
# Install dependencies (first time only)
npm install

# Start the development server
npm run dev
```