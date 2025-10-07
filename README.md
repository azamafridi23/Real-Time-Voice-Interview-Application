# Voice Interview Assistant

A real-time voice interview application built with LiveKit, React, and FastAPI. This application provides an interactive voice-based interview experience with AI agents.

## Demo of a similar AI Agent

[![Watch demo on LinkedIn](thumbnail.png)](https://www.linkedin.com/posts/azam-afridi_ai-voiceai-tts-activity-7333879449664303105-soos?utm_source=share&utm_medium=member_desktop&rcm=ACoAAD_aa4oBH3IbMkbYTjtfVZOhTDZkoF9x_00)

## Features

- Real-time voice communication using LiveKit
- Multi-agent architecture for conducting interviews
- Transcription of both user and agent speech
- Form-based interview process with automatic response tracking

## Project Structure

```
├── backend/
│   ├── app.py          # FastAPI server for token generation
│   └── agent.py        # Multi-agent architecture implementation
├── frontend/           # React application
│   ├── public/         # Static assets
│   └── src/            # React components
├── .env.example        # Example environment variables
└── README.md           # Project documentation
```

## Prerequisites

- Python 3.8+
- Node.js 14+
- LiveKit account
- OpenAI API key
- Deepgram API key
- Cartesia API key (optional)
- ElevenLabs API key (optional)

## Setup

### Backend Setup

1. Clone the repository
2. Create a virtual environment:
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```
   pip install fastapi uvicorn python-dotenv livekit-agents pydantic
   ```
4. Copy `.env.example` to `.env` and fill in your API keys

### Frontend Setup

1. Navigate to the frontend directory:
   ```
   cd frontend
   ```
2. Install dependencies:
   ```
   npm install
   ```
3. Create a `.env` file in the frontend directory with:
   ```
   REACT_APP_FASTAPI_URL=http://localhost:8000
   ```

## Running the Application

1. Start the backend server:
   ```
   python app.py
   ```
2. In a separate terminal, start the frontend:
   ```
   cd frontend
   npm start
   ```
3. Open your browser and navigate to `http://localhost:3000`

## Usage

1. Enter your identity and a room name
2. Click "Join Room" to connect to the LiveKit room
3. Interact with the voice assistant to complete the interview process

## License

MIT

## Acknowledgments

- LiveKit for real-time communication
- OpenAI for AI capabilities
- Deepgram for speech-to-text functionality