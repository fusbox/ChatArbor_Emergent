import React, { useState, useEffect, useRef } from "react";
import { useAuth } from "../contexts/AuthContext";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Star } from "lucide-react";
import { toast } from "sonner";
// Removed ReactMarkdown due to React 19 compatibility issues
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const Chat = () => {
  const { user, logout } = useAuth();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    loadChatHistory();
  }, []);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const loadChatHistory = async () => {
    try {
      const response = await axios.get(`${API}/chat/history`, { withCredentials: true });
      const formattedMessages = response.data.reverse().flatMap(msg => [
        { role: "user", content: msg.message, id: `${msg.id}-user` },
        { role: "assistant", content: msg.response, id: msg.id, messageId: msg.id }
      ]);
      setMessages(formattedMessages);
    } catch (error) {
      console.error("Failed to load chat history:", error);
    }
  };

  const sendMessage = async () => {
    if (!input.trim() || loading) return;

    const userMessage = { role: "user", content: input, id: Date.now() };
    setMessages(prev => [...prev, userMessage]);
    setInput("");
    setLoading(true);

    try {
      const response = await axios.post(
        `${API}/chat`,
        { message: input },
        { withCredentials: true }
      );

      const assistantMessage = {
        role: "assistant",
        content: response.data.message,
        id: Date.now() + 1,
        messageId: response.data.message_id
      };
      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      toast.error("Failed to send message");
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const handleFeedback = async (messageId, rating) => {
    try {
      await axios.post(
        `${API}/feedback`,
        { message_id: messageId, rating },
        { withCredentials: true }
      );
      toast.success("Thank you for your feedback!");
    } catch (error) {
      toast.error("Failed to submit feedback");
    }
  };

  return (
    <div className="flex flex-col h-screen bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 px-6 py-4">
        <div className="flex justify-between items-center max-w-6xl mx-auto">
          <h1 className="text-2xl font-bold text-slate-900">JobPortal AI Chat</h1>
          <div className="flex items-center gap-4">
            <Button
              data-testid="admin-portal-btn"
              variant="outline"
              onClick={() => window.location.href = "/admin"}
            >
              Admin Portal
            </Button>
            <Avatar data-testid="user-avatar">
              <AvatarImage src={user?.picture} />
              <AvatarFallback>{user?.name?.charAt(0) || "U"}</AvatarFallback>
            </Avatar>
            <Button data-testid="logout-btn" variant="ghost" onClick={logout}>
              Logout
            </Button>
          </div>
        </div>
      </header>

      {/* Chat Area */}
      <div className="flex-1 max-w-4xl w-full mx-auto flex flex-col py-6 px-4">
        <ScrollArea data-testid="chat-messages" className="flex-1 pr-4" ref={scrollRef}>
          {messages.length === 0 ? (
            <div className="flex items-center justify-center h-full">
              <div className="text-center space-y-4">
                <h2 className="text-2xl font-bold text-slate-700">Welcome to JobPortal AI!</h2>
                <p className="text-slate-500">Ask me anything about jobs, careers, or job search tips.</p>
              </div>
            </div>
          ) : (
            <div className="space-y-6">
              {messages.map((msg) => (
                <MessageBubble
                  key={msg.id}
                  message={msg}
                  user={user}
                  onFeedback={handleFeedback}
                />
              ))}
            </div>
          )}
          {loading && (
            <div data-testid="loading-indicator" className="flex items-center gap-2 text-slate-500 my-4">
              <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce"></div>
              <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{animationDelay: '0.1s'}}></div>
              <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{animationDelay: '0.2s'}}></div>
            </div>
          )}
        </ScrollArea>

        {/* Input Area */}
        <div className="mt-6 bg-white rounded-2xl shadow-lg p-4">
          <div className="flex gap-2">
            <Textarea
              data-testid="chat-input"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  sendMessage();
                }
              }}
              placeholder="Ask about jobs, career advice, or anything else..."
              className="resize-none border-slate-200"
              rows={3}
            />
            <Button
              data-testid="send-message-btn"
              onClick={sendMessage}
              disabled={loading || !input.trim()}
              className="bg-indigo-600 hover:bg-indigo-700 self-end"
            >
              Send
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
};

const MessageBubble = ({ message, user, onFeedback }) => {
  const isUser = message.role === "user";

  return (
    <div
      data-testid={isUser ? "user-message" : "assistant-message"}
      className={`flex ${isUser ? "justify-end" : "justify-start"} gap-3`}
    >
      {!isUser && (
        <Avatar className="w-8 h-8">
          <AvatarFallback className="bg-indigo-600 text-white">AI</AvatarFallback>
        </Avatar>
      )}
      <div className={`max-w-[70%] space-y-2`}>
        <div
          className={`p-4 rounded-2xl ${
            isUser
              ? "bg-indigo-600 text-white"
              : "bg-white border border-slate-200 text-slate-900"
          }`}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : (
            <div className="prose prose-sm max-w-none whitespace-pre-wrap">
              {message.content}
            </div>
          )}
        </div>
        {!isUser && message.messageId && (
          <div className="flex gap-1" data-testid="feedback-stars">
            {[1, 2, 3, 4, 5].map((rating) => (
              <button
                key={rating}
                data-testid={`feedback-star-${rating}`}
                onClick={() => onFeedback(message.messageId, rating)}
                className="hover:scale-110" style={{transition: 'transform 0.2s'}}
              >
                <Star className="w-4 h-4 text-yellow-500 hover:fill-yellow-500" />
              </button>
            ))}
          </div>
        )}
      </div>
      {isUser && (
        <Avatar className="w-8 h-8">
          <AvatarImage src={user?.picture} />
          <AvatarFallback>{user?.name?.charAt(0) || "U"}</AvatarFallback>
        </Avatar>
      )}
    </div>
  );
};

export default Chat;
