import { useState, useEffect } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { getExams, getSubmissions, startExam, startExamById, createExam } from '@/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { toast } from '@/hooks/use-toast';
import { BookOpen, Clock, Calendar, Plus, FileText, CheckCircle, AlertCircle, Play } from 'lucide-react';

interface Exam {
  id: string;
  title: string;
  description: string;
  professor_id: string;
  duration_minutes: number;
  start_time: string;
  status: string;
  created_at: string;
}

interface Submission {
  id: string;
  exam_id: string;
  score: number | null;
  submitted_at: string;
  exams?: Exam;
}

export default function Learning() {
  const { user } = useAuth();
  const [exams, setExams] = useState<Exam[]>([]);
  const [submissions, setSubmissions] = useState<Submission[]>([]);
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [newExam, setNewExam] = useState({
    title: '',
    description: '',
    duration_minutes: '60',
    start_time: '',
  });

  useEffect(() => {
    fetchExams();
    fetchSubmissions();
  }, [user]);

  const fetchExams = async () => {
    try {
      const data = await getExams();
      setExams(data || []);
    } catch (error) {
      toast({ variant: 'destructive', title: 'Error', description: 'Failed to load exams' });
    }
    setLoading(false);
  };

  const fetchSubmissions = async () => {
    if (!user) return;
    try {
      const data = await getSubmissions();
      setSubmissions(data || []);
    } catch (error) {
      // Silently fail
    }
  };

  const handleCreateExam = async () => {
    if (!user) {
      toast({ variant: 'destructive', title: 'Error', description: 'Please log in to create exams' });
      return;
    }

    if (!newExam.title) {
      toast({ variant: 'destructive', title: 'Error', description: 'Please enter an exam title' });
      return;
    }

    try {
      await createExam({
        title: newExam.title,
        description: newExam.description,
        duration_minutes: parseInt(newExam.duration_minutes) || 60,
        start_time: newExam.start_time || undefined,
      });
      toast({ title: 'Exam created successfully!' });
      setIsCreateDialogOpen(false);
      setNewExam({ title: '', description: '', duration_minutes: '60', start_time: '' });
      fetchExams();
    } catch (error: any) {
      toast({ variant: 'destructive', title: 'Error', description: error.message || 'Failed to create exam' });
    }
  };

  const handleStartExam = async (exam: Exam) => {
    if (!user) return;

    const isProfessor = user.role === 'professor' || user.role === 'admin';
    
    if (isProfessor) {
      // Professor/Admin starting exam - changes state from draft to active
      try {
        await startExamById(exam.id);
        toast({ title: 'Exam started successfully!' });
        fetchExams();
      } catch (error: any) {
        toast({ variant: 'destructive', title: 'Error', description: error.message || 'Failed to start exam' });
      }
    } else {
      // Student taking exam - check if already submitted
      const existing = submissions.find(s => s.exam_id === exam.id);
      if (existing) {
        toast({ variant: 'destructive', title: 'Already submitted', description: 'You have already completed this exam' });
        return;
      }

      // For students, this would open the exam interface
      try {
        await startExam();
        toast({ title: 'Exam started! Notification sent.' });
        // Note: Actual submission would be handled separately
      } catch (error: any) {
        toast({ variant: 'destructive', title: 'Error', description: error.message || 'Failed to start exam' });
      }
    }
  };

  const getStatusBadge = (status: string, startTime: string | null) => {
    const now = new Date();
    const examStart = startTime ? new Date(startTime) : null;

    if (status === 'draft') return { label: 'Draft', color: 'bg-gray-100 text-gray-700' };
    if (status === 'completed') return { label: 'Completed', color: 'bg-blue-100 text-blue-700' };
    if (status === 'active') return { label: 'Active', color: 'bg-green-100 text-green-700' };
    if (examStart && examStart > now) return { label: 'Upcoming', color: 'bg-amber-100 text-amber-700' };
    return { label: 'Scheduled', color: 'bg-purple-100 text-purple-700' };
  };

  const isProfessor = user?.role === 'professor' || user?.role === 'admin';
  // Professors see all exams including drafts, students only see active/scheduled exams
  const availableExams = isProfessor ? exams : exams.filter(e => e.status !== 'draft');
  const hasSubmitted = (examId: string) => submissions.some(s => s.exam_id === examId);

  return (
    <div className="space-y-8 animate-fade-in">
      <div className="flex justify-between items-start">
        <div>
          <h1 className="text-3xl font-display font-bold text-foreground">Learning Center</h1>
          <p className="text-muted-foreground mt-2">Access exams, view results, and track your progress.</p>
        </div>
        <Dialog open={isCreateDialogOpen} onOpenChange={setIsCreateDialogOpen}>
          <DialogTrigger asChild>
            <Button className="gradient-primary hover:opacity-90">
              <Plus className="w-4 h-4 mr-2" />
              Create Exam
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle className="font-display">Create New Exam</DialogTitle>
            </DialogHeader>
            <div className="space-y-4 mt-4">
              <div>
                <Label>Exam Title</Label>
                <Input
                  placeholder="e.g., Midterm Exam - Calculus I"
                  value={newExam.title}
                  onChange={(e) => setNewExam({ ...newExam, title: e.target.value })}
                />
              </div>
              <div>
                <Label>Description</Label>
                <Textarea
                  placeholder="Describe the exam content and instructions..."
                  value={newExam.description}
                  onChange={(e) => setNewExam({ ...newExam, description: e.target.value })}
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label>Duration (minutes)</Label>
                  <Input
                    type="number"
                    value={newExam.duration_minutes}
                    onChange={(e) => setNewExam({ ...newExam, duration_minutes: e.target.value })}
                  />
                </div>
                <div>
                  <Label>Start Time (optional)</Label>
                  <Input
                    type="datetime-local"
                    value={newExam.start_time}
                    onChange={(e) => setNewExam({ ...newExam, start_time: e.target.value })}
                  />
                </div>
              </div>
              <Button onClick={handleCreateExam} className="w-full gradient-primary">
                Create Exam
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      <Tabs defaultValue="exams" className="w-full">
        <TabsList className="mb-6">
          <TabsTrigger value="exams">Available Exams</TabsTrigger>
          <TabsTrigger value="results">My Results</TabsTrigger>
        </TabsList>

        <TabsContent value="exams">
          {availableExams.length === 0 ? (
            <Card className="border-0 shadow-elegant">
              <CardContent className="py-12 text-center">
                <BookOpen className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
                <p className="text-muted-foreground">No exams available at the moment.</p>
              </CardContent>
            </Card>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {availableExams.map((exam, index) => {
                const status = getStatusBadge(exam.status, exam.start_time);
                const submitted = hasSubmitted(exam.id);
                return (
                  <Card 
                    key={exam.id} 
                    className="border-0 shadow-elegant hover:shadow-gold transition-all duration-300"
                    style={{ animationDelay: `${index * 100}ms` }}
                  >
                    <CardHeader>
                      <div className="flex justify-between items-start mb-2">
                        <span className={`text-xs px-2 py-1 rounded-full font-medium ${status.color}`}>
                          {status.label}
                        </span>
                        {submitted && (
                          <CheckCircle className="w-5 h-5 text-green-500" />
                        )}
                      </div>
                      <CardTitle className="text-lg font-display">{exam.title}</CardTitle>
                      <CardDescription className="line-clamp-2">{exam.description}</CardDescription>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-3 mb-4">
                        <div className="flex items-center gap-2 text-sm text-muted-foreground">
                          <Clock className="w-4 h-4" />
                          {exam.duration_minutes} minutes
                        </div>
                        {exam.start_time && (
                          <div className="flex items-center gap-2 text-sm text-muted-foreground">
                            <Calendar className="w-4 h-4" />
                            {new Date(exam.start_time).toLocaleString()}
                          </div>
                        )}
                      </div>
                      <Button
                        className="w-full gradient-primary hover:opacity-90"
                        disabled={!isProfessor && submitted}
                        onClick={() => handleStartExam(exam)}
                      >
                        {!isProfessor && submitted ? (
                          <>
                            <CheckCircle className="w-4 h-4 mr-2" />
                            Completed
                          </>
                        ) : exam.status === 'draft' && isProfessor ? (
                          <>
                            <Play className="w-4 h-4 mr-2" />
                            Start Exam
                          </>
                        ) : !isProfessor ? (
                          <>
                            <Play className="w-4 h-4 mr-2" />
                            Take Exam
                          </>
                        ) : (
                          <>
                            <CheckCircle className="w-4 h-4 mr-2" />
                            Active
                          </>
                        )}
                      </Button>
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          )}
        </TabsContent>

        <TabsContent value="results">
          {submissions.length === 0 ? (
            <Card className="border-0 shadow-elegant">
              <CardContent className="py-12 text-center">
                <FileText className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
                <p className="text-muted-foreground">No exam results yet. Complete an exam to see your results!</p>
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-4">
              {submissions.map((submission) => (
                <Card key={submission.id} className="border-0 shadow-elegant">
                  <CardContent className="p-6">
                    <div className="flex justify-between items-center">
                      <div className="flex items-center gap-4">
                        <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${
                          submission.score && submission.score >= 70 ? 'bg-green-100' : 'bg-amber-100'
                        }`}>
                          {submission.score && submission.score >= 70 ? (
                            <CheckCircle className="w-6 h-6 text-green-600" />
                          ) : (
                            <AlertCircle className="w-6 h-6 text-amber-600" />
                          )}
                        </div>
                        <div>
                          <h3 className="font-semibold text-foreground">
                            {(submission.exams as Exam)?.title || 'Exam'}
                          </h3>
                          <p className="text-sm text-muted-foreground">
                            Submitted {new Date(submission.submitted_at).toLocaleDateString()}
                          </p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className={`text-2xl font-bold ${
                          submission.score && submission.score >= 70 ? 'text-green-600' : 'text-amber-600'
                        }`}>
                          {submission.score !== null ? `${submission.score}%` : 'Pending'}
                        </p>
                        <p className="text-xs text-muted-foreground">
                          {submission.score && submission.score >= 70 ? 'Passed' : 'Needs Review'}
                        </p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
