import { useState, useEffect } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { getNotifications } from '@/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { toast } from '@/hooks/use-toast';
import { Bell, CheckCircle, AlertCircle, Info, AlertTriangle, Check, Trash2 } from 'lucide-react';

interface Notification {
  id: string;
  title: string;
  message: string;
  type: 'info' | 'success' | 'warning' | 'error';
  read: boolean;
  created_at: string;
}

const typeConfig = {
  info: { icon: Info, color: 'text-blue-500', bg: 'bg-blue-50' },
  success: { icon: CheckCircle, color: 'text-green-500', bg: 'bg-green-50' },
  warning: { icon: AlertTriangle, color: 'text-amber-500', bg: 'bg-amber-50' },
  error: { icon: AlertCircle, color: 'text-red-500', bg: 'bg-red-50' },
};

export default function Notifications() {
  const { user } = useAuth();
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchNotifications();
  }, [user]);

  const fetchNotifications = async () => {
    if (!user) return;
    try {
      const data = await getNotifications();
      setNotifications(data.map((n: any) => ({ ...n, type: n.type as Notification['type'] })));
    } catch (error) {
      // Silently fail - will show demo notifications
    }
    setLoading(false);
  };

  const markAsRead = async (id: string) => {
    // TODO: Implement mark as read endpoint in backend
    setNotifications(notifications.map(n => 
      n.id === id ? { ...n, read: true } : n
    ));
  };

  const markAllAsRead = async () => {
    // TODO: Implement mark all as read endpoint in backend
    setNotifications(notifications.map(n => ({ ...n, read: true })));
    toast({ title: 'All notifications marked as read' });
  };

  const unreadCount = notifications.filter(n => !n.read).length;

  // Demo notifications if empty
  const demoNotifications: Notification[] = [
    {
      id: '1',
      title: 'Welcome to UniPortal!',
      message: 'Your account has been successfully created. Explore all the features available to you.',
      type: 'success',
      read: false,
      created_at: new Date().toISOString(),
    },
    {
      id: '2',
      title: 'Room Booking Reminder',
      message: 'Your booking for Conference Room A is scheduled for tomorrow at 3:00 PM.',
      type: 'info',
      read: false,
      created_at: new Date(Date.now() - 3600000).toISOString(),
    },
    {
      id: '3',
      title: 'Exam Scheduled',
      message: 'A new exam "Calculus Midterm" has been scheduled for next week.',
      type: 'warning',
      read: true,
      created_at: new Date(Date.now() - 86400000).toISOString(),
    },
  ];

  const displayNotifications = notifications.length > 0 ? notifications : demoNotifications;

  return (
    <div className="space-y-8 animate-fade-in">
      <div className="flex justify-between items-start">
        <div>
          <h1 className="text-3xl font-display font-bold text-foreground">Notifications</h1>
          <p className="text-muted-foreground mt-2">
            Stay updated with your university activities.
            {unreadCount > 0 && (
              <span className="ml-2 text-accent font-medium">
                {unreadCount} unread
              </span>
            )}
          </p>
        </div>
        {unreadCount > 0 && (
          <Button variant="outline" onClick={markAllAsRead}>
            <Check className="w-4 h-4 mr-2" />
            Mark All Read
          </Button>
        )}
      </div>

      {displayNotifications.length === 0 ? (
        <Card className="border-0 shadow-elegant">
          <CardContent className="py-12 text-center">
            <Bell className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
            <p className="text-muted-foreground">No notifications yet. We'll keep you posted!</p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {displayNotifications.map((notification, index) => {
            const config = typeConfig[notification.type];
            const Icon = config.icon;
            return (
              <Card 
                key={notification.id} 
                className={`border-0 shadow-elegant transition-all duration-300 hover:shadow-gold ${
                  !notification.read ? 'ring-2 ring-accent/20' : ''
                }`}
                style={{ animationDelay: `${index * 100}ms` }}
              >
                <CardContent className="p-6">
                  <div className="flex gap-4">
                    <div className={`w-12 h-12 rounded-xl ${config.bg} flex items-center justify-center flex-shrink-0`}>
                      <Icon className={`w-6 h-6 ${config.color}`} />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex justify-between items-start gap-4">
                        <div>
                          <h3 className={`font-semibold text-foreground ${!notification.read ? 'font-bold' : ''}`}>
                            {notification.title}
                          </h3>
                          <p className="text-sm text-muted-foreground mt-1">
                            {notification.message}
                          </p>
                          <p className="text-xs text-muted-foreground mt-2">
                            {new Date(notification.created_at).toLocaleString()}
                          </p>
                        </div>
                        {!notification.read && notifications.length > 0 && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => markAsRead(notification.id)}
                            className="flex-shrink-0"
                          >
                            <Check className="w-4 h-4" />
                          </Button>
                        )}
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Info Card */}
      <Card className="border-0 shadow-elegant bg-muted/50">
        <CardContent className="p-6">
          <div className="flex items-start gap-4">
            <div className="w-10 h-10 rounded-lg gradient-primary flex items-center justify-center flex-shrink-0">
              <Bell className="w-5 h-5 text-primary-foreground" />
            </div>
            <div>
              <h3 className="font-semibold text-foreground">Notification Settings</h3>
              <p className="text-sm text-muted-foreground mt-1">
                Notifications are automatically generated based on your activities like room bookings, 
                marketplace orders, and exam schedules. They help you stay on top of important updates.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
