import React, { useEffect, useState, useCallback } from 'react';
// Import necessary hooks and components
import {
  useVoiceAssistant,
  BarVisualizer,
  VoiceAssistantControlBar,
  useTrackTranscription,
  useLocalParticipant,
  RoomAudioRenderer,
  useChat,
} from '@livekit/components-react';
import { Track } from 'livekit-client';
import './RoomDisplay.css'; // Import CSS for styling (we'll create this next)

// Modified Message component to handle different message types
const Message = ({ type, text, from }) => {
  let prefix = "";
  let styleType = type; // Use type for styling by default

  if (type === 'chat') {
    prefix = from ? `${from}: ` : "Chat: ";
  } else if (type === 'agent-transcription') {
    prefix = "Agent: ";
    styleType = 'agent'; // Use 'agent' style for agent transcription
  } else if (type === 'user-transcription') {
    prefix = "You: ";
    styleType = 'user'; // Use 'user' style for user transcription
  }

  return (
    <div className="message">
      <strong className={`message-${styleType}`}>{prefix}</strong>
      <span className="message-text">{text}</span>
    </div>
  );
};

function RoomDisplay({ onLeave }) {
  // Use the voice assistant hook
  const { state, audioTrack, agentTranscriptions } = useVoiceAssistant();
  
  // Get local participant for user transcription
  const { localParticipant } = useLocalParticipant();
  
  // Get user transcriptions
  const { segments: userTranscriptions } = useTrackTranscription({
    publication: localParticipant?.getTrackPublication(Track.Source.Microphone),
    source: Track.Source.Microphone,
    participant: localParticipant,
  });

  // Chat hook
  const { chatMessages, send, isSending } = useChat();
  
  // State for combined messages and chat input
  const [messages, setMessages] = useState([]);
  const [chatInput, setChatInput] = useState("");

  // Effect to merge transcriptions and chat messages
  useEffect(() => {
    // Map transcriptions to a common format
    const mappedAgentTranscriptions = (Array.isArray(agentTranscriptions) ? agentTranscriptions.map((t) => ({ 
      timestamp: t.firstReceivedTime || 0,
      text: t.text,
      type: 'agent-transcription',
      id: t.id || `agent-${t.firstReceivedTime}-${t.text.slice(0, 5)}` // Create a pseudo-ID
    })) : []);
    
    const mappedUserTranscriptions = (Array.isArray(userTranscriptions) ? userTranscriptions.map((t) => ({ 
      timestamp: t.firstReceivedTime || 0,
      text: t.text,
      type: 'user-transcription',
      id: t.id || `user-${t.firstReceivedTime}-${t.text.slice(0, 5)}` // Create a pseudo-ID
    })) : []);

    // Map chat messages to a common format
    const mappedChatMessages = (Array.isArray(chatMessages) ? chatMessages.map((msg) => ({ 
      timestamp: msg.timestamp || 0,
      text: msg.message,
      from: msg.from?.identity,
      type: 'chat',
      id: msg.id || `chat-${msg.timestamp}-${msg.from?.identity}` // Use provided ID or create one
    })) : []);

    // Combine all message types
    const allMessages = [
      ...mappedAgentTranscriptions,
      ...mappedUserTranscriptions,
      ...mappedChatMessages,
    ].sort((a, b) => a.timestamp - b.timestamp); // Sort by timestamp
    
    setMessages(allMessages);
    // Note: Removed console logs for brevity, can be re-added if needed
  }, [agentTranscriptions, userTranscriptions, chatMessages]);

  // Handle sending chat message
  const handleSendChat = useCallback((e) => {
    e.preventDefault();
    if (chatInput && !isSending) {
      send(chatInput);
      setChatInput(""); // Clear input after sending
    }
  }, [chatInput, isSending, send]);

  return (
    <div className="voice-assistant-container">
      {/* RoomAudioRenderer handles playback for all subscribed tracks */}
      <RoomAudioRenderer />
      
      {/* Audio Visualizer */}
      <div className="visualizer-container">
        <BarVisualizer state={state} barCount={15} trackRef={audioTrack} />
      </div>
      
      {/* Controls and Conversation */}
      <div className="control-section">
        {/* Standard controls (mute/unmute, etc.) */}
        <VoiceAssistantControlBar />

        {/* Combined Conversation/Chat display */}
        <div className="conversation">
          {messages.map((msg) => (
            <Message key={msg.id} type={msg.type} text={msg.text} from={msg.from} />
          ))}
        </div>
        
        {/* Chat Input Form */}
        <form onSubmit={handleSendChat} className="chat-form">
          <input 
            type="text" 
            value={chatInput}
            onChange={(e) => setChatInput(e.target.value)}
            placeholder="Type your message..."
            disabled={isSending}
            className="chat-input"
          />
          <button type="submit" disabled={isSending} className="chat-send-button">
            {isSending ? "Sending..." : "Send"}
          </button>
        </form>

        {/* Keep the leave button */}
        <button onClick={onLeave} className="leave-button">Leave Room</button>
      </div>
    </div>
  );
}

export default RoomDisplay; 