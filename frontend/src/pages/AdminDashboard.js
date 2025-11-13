import React, { useState, useEffect } from "react";
import { useAuth } from "../contexts/AuthContext";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { toast } from "sonner";
import axios from "axios";
import { Trash2, Plus, Save, Upload, BarChart3 } from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const AdminDashboard = () => {
  const { logout } = useAuth();
  const [analytics, setAnalytics] = useState({});
  const [prompts, setPrompts] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [chatLogs, setChatLogs] = useState([]);
  const [feedback, setFeedback] = useState([]);

  useEffect(() => {
    loadAllData();
  }, []);

  const loadAllData = async () => {
    try {
      const [analyticsRes, promptsRes, docsRes, jobsRes, logsRes, feedbackRes] = await Promise.all([
        axios.get(`${API}/admin/analytics`, { withCredentials: true }),
        axios.get(`${API}/prompts`, { withCredentials: true }),
        axios.get(`${API}/documents`, { withCredentials: true }),
        axios.get(`${API}/jobs`, { withCredentials: true }),
        axios.get(`${API}/admin/chat-logs`, { withCredentials: true }),
        axios.get(`${API}/feedback`, { withCredentials: true })
      ]);

      setAnalytics(analyticsRes.data);
      setPrompts(promptsRes.data);
      setDocuments(docsRes.data);
      setJobs(jobsRes.data);
      setChatLogs(logsRes.data);
      setFeedback(feedbackRes.data);
    } catch (error) {
      toast.error("Failed to load data");
      console.error(error);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 px-6 py-4">
        <div className="max-w-7xl mx-auto flex justify-between items-center">
          <h1 className="text-2xl font-bold text-slate-900">Admin Dashboard</h1>
          <div className="flex gap-3">
            <Button
              data-testid="back-to-chat-btn"
              variant="outline"
              onClick={() => window.location.href = "/chat"}
            >
              Back to Chat
            </Button>
            <Button data-testid="admin-logout-btn" variant="ghost" onClick={logout}>
              Logout
            </Button>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto p-6">
        {/* Analytics Cards */}
        <div data-testid="analytics-section" className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-4 mb-8">
          <StatCard title="Users" value={analytics.total_users || 0} />
          <StatCard title="Chats" value={analytics.total_chats || 0} />
          <StatCard title="Jobs" value={analytics.total_jobs || 0} />
          <StatCard title="Documents" value={analytics.total_documents || 0} />
          <StatCard title="Feedback" value={analytics.total_feedback || 0} />
          <StatCard title="Avg Rating" value={(analytics.average_rating || 0).toFixed(1)} icon={<BarChart3 className="w-4 h-4" />} />
        </div>

        {/* Tabs */}
        <Tabs defaultValue="prompts" className="w-full">
          <TabsList data-testid="admin-tabs" className="grid w-full grid-cols-5 bg-white">
            <TabsTrigger value="prompts">Prompts</TabsTrigger>
            <TabsTrigger value="training">Training Data</TabsTrigger>
            <TabsTrigger value="jobs">Jobs</TabsTrigger>
            <TabsTrigger value="logs">Chat Logs</TabsTrigger>
            <TabsTrigger value="feedback">Feedback</TabsTrigger>
          </TabsList>

          <TabsContent value="prompts">
            <PromptsManager prompts={prompts} reload={loadAllData} />
          </TabsContent>

          <TabsContent value="training">
            <TrainingDataManager documents={documents} reload={loadAllData} />
          </TabsContent>

          <TabsContent value="jobs">
            <JobsManager jobs={jobs} reload={loadAllData} />
          </TabsContent>

          <TabsContent value="logs">
            <ChatLogsViewer logs={chatLogs} />
          </TabsContent>

          <TabsContent value="feedback">
            <FeedbackViewer feedback={feedback} />
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
};

const StatCard = ({ title, value, icon }) => (
  <Card data-testid={`stat-${title.toLowerCase()}`}>
    <CardHeader className="pb-2">
      <CardDescription className="flex items-center gap-1">
        {icon}
        {title}
      </CardDescription>
    </CardHeader>
    <CardContent>
      <p className="text-3xl font-bold text-slate-900">{value}</p>
    </CardContent>
  </Card>
);

const PromptsManager = ({ prompts, reload }) => {
  const [newPrompt, setNewPrompt] = useState({ name: "", content: "" });
  const [editingId, setEditingId] = useState(null);

  const createPrompt = async () => {
    if (!newPrompt.name || !newPrompt.content) {
      toast.error("Name and content are required");
      return;
    }

    try {
      await axios.post(`${API}/prompts`, newPrompt, { withCredentials: true });
      toast.success("Prompt created");
      setNewPrompt({ name: "", content: "" });
      reload();
    } catch (error) {
      toast.error("Failed to create prompt");
    }
  };

  const activatePrompt = async (id) => {
    try {
      await axios.put(`${API}/prompts/${id}`, { is_active: true }, { withCredentials: true });
      toast.success("Prompt activated");
      reload();
    } catch (error) {
      toast.error("Failed to activate prompt");
    }
  };

  const deletePrompt = async (id) => {
    try {
      await axios.delete(`${API}/prompts/${id}`, { withCredentials: true });
      toast.success("Prompt deleted");
      reload();
    } catch (error) {
      toast.error("Failed to delete prompt");
    }
  };

  return (
    <Card data-testid="prompts-manager">
      <CardHeader>
        <CardTitle>System Prompts</CardTitle>
        <CardDescription>Manage AI assistant system prompts</CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Create New Prompt */}
        <div className="space-y-3 p-4 border border-slate-200 rounded-lg">
          <h3 className="font-semibold">Create New Prompt</h3>
          <Input
            data-testid="prompt-name-input"
            placeholder="Prompt Name"
            value={newPrompt.name}
            onChange={(e) => setNewPrompt({ ...newPrompt, name: e.target.value })}
          />
          <Textarea
            data-testid="prompt-content-input"
            placeholder="Prompt Content"
            value={newPrompt.content}
            onChange={(e) => setNewPrompt({ ...newPrompt, content: e.target.value })}
            rows={4}
          />
          <Button data-testid="create-prompt-btn" onClick={createPrompt} className="w-full">
            <Plus className="w-4 h-4 mr-2" /> Create Prompt
          </Button>
        </div>

        {/* Existing Prompts */}
        <ScrollArea className="h-[400px]">
          <div className="space-y-3">
            {prompts.map((prompt) => (
              <div key={prompt.id} data-testid={`prompt-${prompt.id}`} className="p-4 border border-slate-200 rounded-lg space-y-2">
                <div className="flex justify-between items-start">
                  <div>
                    <h4 className="font-semibold">{prompt.name}</h4>
                    {prompt.is_active && <Badge className="mt-1">Active</Badge>}
                  </div>
                  <div className="flex gap-2">
                    {!prompt.is_active && (
                      <Button
                        data-testid={`activate-prompt-${prompt.id}`}
                        size="sm"
                        variant="outline"
                        onClick={() => activatePrompt(prompt.id)}
                      >
                        Activate
                      </Button>
                    )}
                    <Button
                      data-testid={`delete-prompt-${prompt.id}`}
                      size="sm"
                      variant="destructive"
                      onClick={() => deletePrompt(prompt.id)}
                    >
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
                <p className="text-sm text-slate-600">{prompt.content}</p>
              </div>
            ))}
          </div>
        </ScrollArea>
      </CardContent>
    </Card>
  );
};

const TrainingDataManager = ({ documents, reload }) => {
  const [uploading, setUploading] = useState(false);

  const handleUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setUploading(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      await axios.post(`${API}/documents/upload`, formData, {
        withCredentials: true,
        headers: { "Content-Type": "multipart/form-data" }
      });
      toast.success("Document uploaded");
      reload();
    } catch (error) {
      toast.error("Failed to upload document");
    } finally {
      setUploading(false);
    }
  };

  const deleteDocument = async (id) => {
    try {
      await axios.delete(`${API}/documents/${id}`, { withCredentials: true });
      toast.success("Document deleted");
      reload();
    } catch (error) {
      toast.error("Failed to delete document");
    }
  };

  return (
    <Card data-testid="training-data-manager">
      <CardHeader>
        <CardTitle>Training Data</CardTitle>
        <CardDescription>Upload documents for RAG context</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="border-2 border-dashed border-slate-300 rounded-lg p-8 text-center">
          <Upload className="w-12 h-12 mx-auto mb-4 text-slate-400" />
          <label className="cursor-pointer">
            <span className="text-indigo-600 hover:text-indigo-700 font-semibold">
              Click to upload
            </span>
            <span className="text-slate-600"> or drag and drop</span>
            <input
              data-testid="file-upload-input"
              type="file"
              className="hidden"
              onChange={handleUpload}
              disabled={uploading}
              accept=".pdf,.txt"
            />
          </label>
          <p className="text-sm text-slate-500 mt-2">PDF or TXT files</p>
        </div>

        <ScrollArea className="h-[400px]">
          <div className="space-y-2">
            {documents.map((doc) => (
              <div
                key={doc.id}
                data-testid={`document-${doc.id}`}
                className="flex justify-between items-center p-3 border border-slate-200 rounded-lg"
              >
                <span className="text-sm font-medium">{doc.filename}</span>
                <Button
                  data-testid={`delete-doc-${doc.id}`}
                  size="sm"
                  variant="destructive"
                  onClick={() => deleteDocument(doc.id)}
                >
                  <Trash2 className="w-4 h-4" />
                </Button>
              </div>
            ))}
          </div>
        </ScrollArea>
      </CardContent>
    </Card>
  );
};

const JobsManager = ({ jobs, reload }) => {
  const [newJob, setNewJob] = useState({
    title: "",
    company: "",
    location: "",
    description: "",
    requirements: "",
    salary_range: "",
    job_type: "Full-time"
  });

  const createJob = async () => {
    if (!newJob.title || !newJob.company || !newJob.description) {
      toast.error("Title, company, and description are required");
      return;
    }

    try {
      const jobData = {
        ...newJob,
        requirements: newJob.requirements.split("\n").filter(r => r.trim())
      };
      await axios.post(`${API}/jobs`, jobData, { withCredentials: true });
      toast.success("Job created");
      setNewJob({
        title: "",
        company: "",
        location: "",
        description: "",
        requirements: "",
        salary_range: "",
        job_type: "Full-time"
      });
      reload();
    } catch (error) {
      toast.error("Failed to create job");
    }
  };

  const deleteJob = async (id) => {
    try {
      await axios.delete(`${API}/jobs/${id}`, { withCredentials: true });
      toast.success("Job deleted");
      reload();
    } catch (error) {
      toast.error("Failed to delete job");
    }
  };

  return (
    <Card data-testid="jobs-manager">
      <CardHeader>
        <CardTitle>Job Listings</CardTitle>
        <CardDescription>Manage job postings</CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Create New Job */}
        <div className="space-y-3 p-4 border border-slate-200 rounded-lg">
          <h3 className="font-semibold">Create New Job</h3>
          <div className="grid grid-cols-2 gap-3">
            <Input
              data-testid="job-title-input"
              placeholder="Job Title"
              value={newJob.title}
              onChange={(e) => setNewJob({ ...newJob, title: e.target.value })}
            />
            <Input
              data-testid="job-company-input"
              placeholder="Company"
              value={newJob.company}
              onChange={(e) => setNewJob({ ...newJob, company: e.target.value })}
            />
            <Input
              data-testid="job-location-input"
              placeholder="Location"
              value={newJob.location}
              onChange={(e) => setNewJob({ ...newJob, location: e.target.value })}
            />
            <Input
              data-testid="job-salary-input"
              placeholder="Salary Range"
              value={newJob.salary_range}
              onChange={(e) => setNewJob({ ...newJob, salary_range: e.target.value })}
            />
          </div>
          <Textarea
            data-testid="job-description-input"
            placeholder="Job Description"
            value={newJob.description}
            onChange={(e) => setNewJob({ ...newJob, description: e.target.value })}
            rows={3}
          />
          <Textarea
            data-testid="job-requirements-input"
            placeholder="Requirements (one per line)"
            value={newJob.requirements}
            onChange={(e) => setNewJob({ ...newJob, requirements: e.target.value })}
            rows={3}
          />
          <Button data-testid="create-job-btn" onClick={createJob} className="w-full">
            <Plus className="w-4 h-4 mr-2" /> Create Job
          </Button>
        </div>

        {/* Existing Jobs */}
        <ScrollArea className="h-[400px]">
          <div className="space-y-3">
            {jobs.map((job) => (
              <div key={job.id} data-testid={`job-${job.id}`} className="p-4 border border-slate-200 rounded-lg space-y-2">
                <div className="flex justify-between items-start">
                  <div>
                    <h4 className="font-semibold">{job.title}</h4>
                    <p className="text-sm text-slate-600">{job.company} • {job.location}</p>
                  </div>
                  <Button
                    data-testid={`delete-job-${job.id}`}
                    size="sm"
                    variant="destructive"
                    onClick={() => deleteJob(job.id)}
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                </div>
                <p className="text-sm text-slate-700">{job.description}</p>
              </div>
            ))}
          </div>
        </ScrollArea>
      </CardContent>
    </Card>
  );
};

const ChatLogsViewer = ({ logs }) => (
  <Card data-testid="chat-logs-viewer">
    <CardHeader>
      <CardTitle>Chat Logs</CardTitle>
      <CardDescription>View all conversations</CardDescription>
    </CardHeader>
    <CardContent>
      <ScrollArea className="h-[600px]">
        <div className="space-y-4">
          {logs.map((log) => (
            <div key={log.id} data-testid={`chat-log-${log.id}`} className="p-4 border border-slate-200 rounded-lg space-y-2">
              <div className="text-sm text-slate-500">
                User: {log.user_id} • {new Date(log.timestamp).toLocaleString()}
              </div>
              <div className="space-y-2">
                <div className="p-2 bg-slate-100 rounded">
                  <strong>Q:</strong> {log.message}
                </div>
                <div className="p-2 bg-blue-50 rounded">
                  <strong>A:</strong> {log.response}
                </div>
              </div>
            </div>
          ))}
        </div>
      </ScrollArea>
    </CardContent>
  </Card>
);

const FeedbackViewer = ({ feedback }) => (
  <Card data-testid="feedback-viewer">
    <CardHeader>
      <CardTitle>User Feedback</CardTitle>
      <CardDescription>View ratings and comments</CardDescription>
    </CardHeader>
    <CardContent>
      <ScrollArea className="h-[600px]">
        <div className="space-y-3">
          {feedback.map((fb) => (
            <div key={fb.id} data-testid={`feedback-${fb.id}`} className="p-4 border border-slate-200 rounded-lg">
              <div className="flex justify-between items-start mb-2">
                <span className="text-sm text-slate-500">
                  {new Date(fb.timestamp).toLocaleString()}
                </span>
                <Badge variant={fb.rating >= 4 ? "default" : "secondary"}>
                  {fb.rating} ⭐
                </Badge>
              </div>
              {fb.comment && (
                <p className="text-sm text-slate-700 mt-2">{fb.comment}</p>
              )}
            </div>
          ))}
        </div>
      </ScrollArea>
    </CardContent>
  </Card>
);

export default AdminDashboard;
