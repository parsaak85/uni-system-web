import { useAuth } from '@/contexts/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { CalendarDays, ShoppingBag, BookOpen, Bell, TrendingUp, Users, Clock } from 'lucide-react';

const stats = [
  { title: 'Upcoming Bookings', value: '3', icon: CalendarDays, color: 'text-blue-500', bg: 'bg-blue-50' },
  { title: 'Active Orders', value: '2', icon: ShoppingBag, color: 'text-green-500', bg: 'bg-green-50' },
  { title: 'Pending Exams', value: '1', icon: BookOpen, color: 'text-purple-500', bg: 'bg-purple-50' },
  { title: 'Notifications', value: '5', icon: Bell, color: 'text-amber-500', bg: 'bg-amber-50' },
];

const quickActions = [
  { title: 'Book a Room', description: 'Reserve study rooms or meeting spaces', icon: CalendarDays, href: '/dashboard/booking' },
  { title: 'Browse Market', description: 'Find textbooks, supplies, and more', icon: ShoppingBag, href: '/dashboard/marketplace' },
  { title: 'View Exams', description: 'Check upcoming tests and assignments', icon: BookOpen, href: '/dashboard/learning' },
];

export default function Dashboard() {
  const { user } = useAuth();
  const userName = user?.user_metadata?.full_name || user?.email?.split('@')[0] || 'Student';

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-display font-bold text-foreground">
          Welcome back, <span className="text-gradient">{userName}</span>
        </h1>
        <p className="text-muted-foreground mt-2">
          Here's what's happening with your university activities today.
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((stat, index) => (
          <Card 
            key={stat.title} 
            className="border-0 shadow-elegant hover:shadow-gold transition-shadow duration-300"
            style={{ animationDelay: `${index * 100}ms` }}
          >
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-muted-foreground">{stat.title}</p>
                  <p className="text-3xl font-bold text-foreground mt-1">{stat.value}</p>
                </div>
                <div className={`w-12 h-12 rounded-xl ${stat.bg} flex items-center justify-center`}>
                  <stat.icon className={`w-6 h-6 ${stat.color}`} />
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Quick Actions */}
      <div>
        <h2 className="text-xl font-display font-semibold text-foreground mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {quickActions.map((action, index) => (
            <a
              key={action.title}
              href={action.href}
              className="group"
              style={{ animationDelay: `${(index + 4) * 100}ms` }}
            >
              <Card className="h-full border-0 shadow-elegant hover:shadow-gold transition-all duration-300 group-hover:-translate-y-1">
                <CardContent className="p-6">
                  <div className="w-12 h-12 rounded-xl gradient-primary flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                    <action.icon className="w-6 h-6 text-primary-foreground" />
                  </div>
                  <h3 className="text-lg font-semibold text-foreground group-hover:text-accent transition-colors">
                    {action.title}
                  </h3>
                  <p className="text-sm text-muted-foreground mt-1">{action.description}</p>
                </CardContent>
              </Card>
            </a>
          ))}
        </div>
      </div>

      {/* Activity Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="border-0 shadow-elegant">
          <CardHeader>
            <CardTitle className="text-lg font-display flex items-center gap-2">
              <TrendingUp className="w-5 h-5 text-accent" />
              Recent Activity
            </CardTitle>
            <CardDescription>Your latest platform interactions</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {[
                { text: 'Booked Conference Room A', time: '2 hours ago', type: 'booking' },
                { text: 'Purchased "Data Structures" book', time: '1 day ago', type: 'order' },
                { text: 'Submitted Calculus Exam', time: '3 days ago', type: 'exam' },
              ].map((activity, i) => (
                <div key={i} className="flex items-center gap-4 p-3 rounded-lg bg-muted/50">
                  <div className="w-2 h-2 rounded-full bg-accent" />
                  <div className="flex-1">
                    <p className="text-sm font-medium text-foreground">{activity.text}</p>
                    <p className="text-xs text-muted-foreground">{activity.time}</p>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card className="border-0 shadow-elegant">
          <CardHeader>
            <CardTitle className="text-lg font-display flex items-center gap-2">
              <Clock className="w-5 h-5 text-accent" />
              Upcoming Schedule
            </CardTitle>
            <CardDescription>Your next appointments and deadlines</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {[
                { title: 'Study Room 101', time: 'Today, 3:00 PM', type: 'Room Booking' },
                { title: 'Physics Midterm', time: 'Tomorrow, 9:00 AM', type: 'Exam' },
                { title: 'Order Pickup', time: 'Dec 6, 2:00 PM', type: 'Marketplace' },
              ].map((item, i) => (
                <div key={i} className="flex items-center gap-4 p-3 rounded-lg border border-border">
                  <div className="flex-1">
                    <p className="text-sm font-medium text-foreground">{item.title}</p>
                    <p className="text-xs text-muted-foreground">{item.time}</p>
                  </div>
                  <span className="text-xs px-2 py-1 rounded-full bg-accent/10 text-accent font-medium">
                    {item.type}
                  </span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
