import { useState, useEffect } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { getRooms, getBookings, bookRoom, cancelBooking as cancelBookingAPI } from '@/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { toast } from '@/hooks/use-toast';
import { MapPin, Users, Wifi, Monitor, Calendar, Clock, Plus } from 'lucide-react';

interface Room {
  id: string;
  name: string;
  capacity?: number;
  type?: string;
  status?: string;
  building?: string;
  floor?: number;
  amenities?: string[];
}

interface Booking {
  id: string;
  room_id?: string;
  room?: string;
  title?: string | null;
  start_time: string;
  end_time: string;
  status: string;
  rooms?: Room;
}

const amenityIcons: Record<string, typeof Wifi> = {
  wifi: Wifi,
  projector: Monitor,
  whiteboard: Monitor,
  tv_screen: Monitor,
  microphone: Monitor,
  video_conference: Monitor,
};

export default function Booking() {
  const { user } = useAuth();
  const [rooms, setRooms] = useState<Room[]>([]);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [selectedRoom, setSelectedRoom] = useState<Room | null>(null);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [bookingForm, setBookingForm] = useState({
    title: '',
    date: '',
    startTime: '',
    endTime: '',
  });

  useEffect(() => {
    fetchRooms();
    fetchBookings();
  }, [user]);

  const fetchRooms = async () => {
    try {
      const data = await getRooms();
      setRooms(data || []);
    } catch (error: any) {
      toast({ variant: 'destructive', title: 'Error', description: error.message || 'Failed to load rooms' });
    }
    setLoading(false);
  };

  const fetchBookings = async () => {
    if (!user) return;
    try {
      const data = await getBookings();
      setBookings(data || []);
    } catch (error) {
      // Silently fail - bookings will be empty
    }
  };

  const handleBookRoom = async () => {
    if (!selectedRoom || !user) return;

    const startTime = new Date(`${bookingForm.date}T${bookingForm.startTime}`);
    const endTime = new Date(`${bookingForm.date}T${bookingForm.endTime}`);

    if (endTime <= startTime) {
      toast({ variant: 'destructive', title: 'Invalid time', description: 'End time must be after start time' });
      return;
    }

    try {
      await bookRoom({
        room: selectedRoom.name,
        start: startTime.toISOString(),
        end: endTime.toISOString(),
        title: bookingForm.title || 'Booking',
      });
      toast({ title: 'Room booked successfully!' });
      setIsDialogOpen(false);
      setBookingForm({ title: '', date: '', startTime: '', endTime: '' });
      fetchBookings();
    } catch (error: any) {
      toast({ variant: 'destructive', title: 'Booking failed', description: error.message || 'Failed to book room' });
    }
  };

  const handleCancelBooking = async (id: string) => {
    if (!confirm('Are you sure you want to cancel this booking?')) {
      return;
    }

    try {
      await cancelBookingAPI(id);
      toast({ title: 'Booking cancelled successfully!' });
      fetchBookings();
    } catch (error: any) {
      toast({ variant: 'destructive', title: 'Cancellation failed', description: error.message || 'Failed to cancel booking' });
    }
  };

  return (
    <div className="space-y-8 animate-fade-in">
      <div>
        <h1 className="text-3xl font-display font-bold text-foreground">Room Booking</h1>
        <p className="text-muted-foreground mt-2">Reserve study rooms, meeting spaces, and lecture halls.</p>
      </div>

      {/* Available Rooms */}
      <div>
        <h2 className="text-xl font-display font-semibold text-foreground mb-4">Available Rooms</h2>
        {loading ? (
          <Card className="border-0 shadow-elegant">
            <CardContent className="py-12 text-center">
              <p className="text-muted-foreground">Loading rooms...</p>
            </CardContent>
          </Card>
        ) : rooms.length === 0 ? (
          <Card className="border-0 shadow-elegant">
            <CardContent className="py-12 text-center">
              <p className="text-muted-foreground">No rooms available at the moment.</p>
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {rooms.map((room, index) => (
            <Card 
              key={room.id} 
              className="border-0 shadow-elegant hover:shadow-gold transition-all duration-300 hover:-translate-y-1"
              style={{ animationDelay: `${index * 100}ms` }}
            >
              <CardHeader className="pb-3">
                <div className="flex justify-between items-start">
                  <div>
                    <CardTitle className="text-lg font-display">{room.name}</CardTitle>
                    <CardDescription className="flex items-center gap-1 mt-1">
                      <MapPin className="w-3 h-3" />
                      {room.building ? `${room.building}${room.floor ? `, Floor ${room.floor}` : ''}` : room.type || 'Room'}
                    </CardDescription>
                  </div>
                  {room.capacity && (
                    <div className="flex items-center gap-1 text-sm text-muted-foreground">
                      <Users className="w-4 h-4" />
                      {room.capacity}
                    </div>
                  )}
                </div>
              </CardHeader>
              <CardContent>
                {room.amenities && room.amenities.length > 0 && (
                  <div className="flex flex-wrap gap-2 mb-4">
                    {room.amenities.map((amenity) => (
                      <span
                        key={amenity}
                        className="text-xs px-2 py-1 rounded-full bg-muted text-muted-foreground capitalize"
                      >
                        {amenity.replace('_', ' ')}
                      </span>
                    ))}
                  </div>
                )}
                <Dialog open={isDialogOpen && selectedRoom?.id === room.id} onOpenChange={(open) => {
                  setIsDialogOpen(open);
                  if (open) setSelectedRoom(room);
                }}>
                  <DialogTrigger asChild>
                    <Button className="w-full gradient-primary hover:opacity-90">
                      <Plus className="w-4 h-4 mr-2" />
                      Book Now
                    </Button>
                  </DialogTrigger>
                  <DialogContent>
                    <DialogHeader>
                      <DialogTitle className="font-display">Book {room.name}</DialogTitle>
                    </DialogHeader>
                    <div className="space-y-4 mt-4">
                      <div>
                        <Label htmlFor="title">Booking Title</Label>
                        <Input
                          id="title"
                          placeholder="Team meeting, Study session, etc."
                          value={bookingForm.title}
                          onChange={(e) => setBookingForm({ ...bookingForm, title: e.target.value })}
                        />
                      </div>
                      <div>
                        <Label htmlFor="date">Date</Label>
                        <Input
                          id="date"
                          type="date"
                          value={bookingForm.date}
                          onChange={(e) => setBookingForm({ ...bookingForm, date: e.target.value })}
                        />
                      </div>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <Label htmlFor="startTime">Start Time</Label>
                          <Input
                            id="startTime"
                            type="time"
                            value={bookingForm.startTime}
                            onChange={(e) => setBookingForm({ ...bookingForm, startTime: e.target.value })}
                          />
                        </div>
                        <div>
                          <Label htmlFor="endTime">End Time</Label>
                          <Input
                            id="endTime"
                            type="time"
                            value={bookingForm.endTime}
                            onChange={(e) => setBookingForm({ ...bookingForm, endTime: e.target.value })}
                          />
                        </div>
                      </div>
                      <Button onClick={handleBookRoom} className="w-full gradient-primary">
                        Confirm Booking
                      </Button>
                    </div>
                  </DialogContent>
                </Dialog>
              </CardContent>
            </Card>
            ))}
          </div>
        )}
      </div>

      {/* My Bookings */}
      <div>
        <h2 className="text-xl font-display font-semibold text-foreground mb-4">My Bookings</h2>
        {bookings.length === 0 ? (
          <Card className="border-0 shadow-elegant">
            <CardContent className="py-12 text-center">
              <Calendar className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
              <p className="text-muted-foreground">No bookings yet. Reserve a room to get started!</p>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {bookings.map((booking) => (
              <Card key={booking.id} className="border-0 shadow-elegant">
                <CardContent className="p-6">
                  <div className="flex justify-between items-center">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 rounded-xl gradient-primary flex items-center justify-center">
                        <Calendar className="w-6 h-6 text-primary-foreground" />
                      </div>
                      <div>
                        <h3 className="font-semibold text-foreground">{booking.title || 'Booking'}</h3>
                        <p className="text-sm text-muted-foreground">
                          {booking.room || (booking.rooms as Room)?.name || 'Room'} • {new Date(booking.start_time).toLocaleDateString()}
                        </p>
                        <p className="text-xs text-muted-foreground flex items-center gap-1 mt-1">
                          <Clock className="w-3 h-3" />
                          {new Date(booking.start_time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} - 
                          {new Date(booking.end_time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className={`text-xs px-3 py-1 rounded-full font-medium ${
                        booking.status === 'confirmed' ? 'bg-green-100 text-green-700' :
                        booking.status === 'cancelled' ? 'bg-red-100 text-red-700' :
                        'bg-amber-100 text-amber-700'
                      }`}>
                        {booking.status}
                      </span>
                      {booking.status === 'confirmed' && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => handleCancelBooking(booking.id)}
                          className="text-destructive hover:text-destructive"
                        >
                          Cancel
                        </Button>
                      )}
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
