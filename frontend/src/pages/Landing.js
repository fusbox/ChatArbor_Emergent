import React, { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import { Button } from "@/components/ui/button";
import { Briefcase, MessageSquare, Brain, TrendingUp } from "lucide-react";

const Landing = () => {
  const { user, login } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (user) {
      navigate("/chat");
    }
  }, [user, navigate]);

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-100">
      {/* Header */}
      <header className="container mx-auto px-6 py-8">
        <nav className="flex justify-between items-center">
          <div className="flex items-center gap-2">
            <Briefcase className="w-8 h-8 text-indigo-600" />
            <span className="text-2xl font-bold text-slate-900">JobPortal AI</span>
          </div>
          <Button 
            data-testid="header-login-btn"
            onClick={login}
            className="bg-indigo-600 hover:bg-indigo-700"
          >
            Sign In
          </Button>
        </nav>
      </header>

      {/* Hero Section */}
      <section className="container mx-auto px-6 py-20">
        <div className="max-w-4xl mx-auto text-center space-y-8">
          <h1 className="text-5xl sm:text-6xl lg:text-7xl font-bold text-slate-900 leading-tight">
            Find Your Dream Job with{" "}
            <span className="bg-gradient-to-r from-indigo-600 to-blue-600 bg-clip-text text-transparent">
              AI-Powered Assistant
            </span>
          </h1>
          <p className="text-lg sm:text-xl text-slate-600 max-w-2xl mx-auto">
            Get personalized job recommendations, career advice, and instant answers to your career questions through our intelligent chatbot.
          </p>
          <div className="flex gap-4 justify-center pt-4">
            <Button
              data-testid="hero-get-started-btn"
              onClick={login}
              size="lg"
              className="bg-indigo-600 hover:bg-indigo-700 text-lg px-8 py-6"
            >
              Get Started Free
            </Button>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="container mx-auto px-6 py-16">
        <div className="max-w-6xl mx-auto">
          <h2 className="text-3xl font-bold text-center mb-12 text-slate-900">Why Choose JobPortal AI?</h2>
          <div className="grid md:grid-cols-3 gap-8">
            <FeatureCard
              icon={<Brain className="w-12 h-12 text-indigo-600" />}
              title="Smart Job Matching"
              description="Our AI understands your skills and preferences to recommend the perfect opportunities."
            />
            <FeatureCard
              icon={<MessageSquare className="w-12 h-12 text-blue-600" />}
              title="24/7 Career Advisor"
              description="Get instant answers to your career questions anytime, anywhere with persistent chat history."
            />
            <FeatureCard
              icon={<TrendingUp className="w-12 h-12 text-purple-600" />}
              title="Personalized Insights"
              description="Receive tailored career advice based on your unique profile and job market trends."
            />
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="container mx-auto px-6 py-20">
        <div className="max-w-4xl mx-auto bg-white rounded-3xl shadow-xl p-12 text-center">
          <h2 className="text-4xl font-bold mb-4 text-slate-900">Ready to Transform Your Job Search?</h2>
          <p className="text-xl text-slate-600 mb-8">
            Join thousands of job seekers finding their perfect match with AI assistance.
          </p>
          <Button
            data-testid="cta-start-chatting-btn"
            onClick={login}
            size="lg"
            className="bg-indigo-600 hover:bg-indigo-700 text-lg px-10 py-6"
          >
            Start Chatting Now
          </Button>
        </div>
      </section>

      {/* Footer */}
      <footer className="container mx-auto px-6 py-8 border-t border-slate-200">
        <p className="text-center text-slate-600">© 2025 JobPortal AI. Powered by Gemini 2.0 Flash.</p>
      </footer>
    </div>
  );
};

const FeatureCard = ({ icon, title, description }) => {
  return (
    <div className="bg-white rounded-2xl p-8 shadow-lg hover:shadow-xl hover:scale-105" style={{transition: 'transform 0.2s, box-shadow 0.2s'}}>
      <div className="mb-4">{icon}</div>
      <h3 className="text-xl font-bold mb-3 text-slate-900">{title}</h3>
      <p className="text-slate-600">{description}</p>
    </div>
  );
};

export default Landing;
