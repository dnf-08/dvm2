from django.db import models
from django.conf import settings
import uuid
from django.core.validators import MinValueValidator
# Create your models here.

class Event(models.Model):

    """An event is something an organizer conducts.

        A bookable occurance of an event is called a session.

        This model defines the data stored which is relevant to each event that being the organizer's name,
        it's title, description, kind(ticket or slot) and it's venue.    
        """
    
    #import the organization model from accounts as a foreign key for the event model
    organization = models.ForeignKey("accounts.Organization", on_delete=models.CASCADE, related_name = "events")
    title = models.CharField(max_length = 50)
    description = models.TextField()
    class Kind(models.TextChoices):
        TICKET = "TICKET","Ticket"  
        SLOT = "SLOT", "Slot"

    kind = models.CharField(max_length=10, choices=Kind.choices)
    venue =models.CharField(max_length=50)

    #__str__ is a special method which would return a human readable representation of an object
    def __str__(self):
        return self.title


class Session(models.Model):
    """A bookable occurance of an event is called a session
    
        Each session has its own start time, end time, maximum capacity, price and number of seats already booked

        ticket events can have only one session wheras slot events can have multiple.
    """
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="sessions")
    start_time = models.DateTimeField()
    end_time = models.DateTimeField() 
    capacity = models.IntegerField(validators=[MinValueValidator(1)])
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    seats_booked = models.IntegerField(default= 0)
    #here class Meta is being used to ensure that seat booked will never be greater than capacity for the event.
    #this is done using the Q object(which is used to wrap a condition) 
    #and F(which references the value of the column of the row being looked at)
    class Meta:
        constraints= [
            models.CheckConstraint(condition = models.Q(seats_booked__lte= models.F("capacity")), 
            name = "seat_booked_lte"),
            models.CheckConstraint(condition=models.Q(capacity__gte=1), name="session_capacity_gte1"),
            models.CheckConstraint(condition=models.Q(price__gte=0), name="session_price_gte0"),
            ]
    def duration(self):
         return self.end_time - self.start_time
    def remaining(self):
            return self.capacity - self.seats_booked  
    def __str__(self):
         return f"this session is of the event {self.event.title} and it starts at {self.start_time}" 

#bookings model is used to implement a system where users can purchase a certain session involing a wallet transaction
class Booking(models.Model):
     """
     Describes one purchase that a customer does for a certain sesssion. A single customer can have multiple bookings of the same session.

     A booking is created using book_session from events/bookings.py
     """
     user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bookings")#each user can have multiple bookings
     session = models.ForeignKey(Session, on_delete = models.PROTECT, related_name= "bookings" )
     quantity = models.IntegerField()
     totalprice = models.DecimalField(max_digits=10, decimal_places=2, default=0)
     payment = models.OneToOneField("accounts.WalletTransaction", null = True, blank=True, 
                                    on_delete= models.PROTECT, related_name="bookings")
     #null=True means that that this field can be empty and blank means it's accetable to submit this field as empty
     #PROTECT is used over here to ensure that any session which has a booking can't be delete, 

     created_at = models.DateTimeField(auto_now_add=True) #auto_now_add will add the time the booking was made automatically
     def __str__(self):
        return f"{self.user} has booked a session of '{self.session.event.title}'"


#the tickets model gives one unit which gives admission to an event
class Ticket(models.Model):
    """
    The ticket model decribes the unique entry passes a user has for a session oo an event.
    """
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        CONSUMED = "CONSUMED", "Consumed" #done like this cause its stored as (value stored in db, value shown to user)
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="tickets")#CASCADE is used to ensure that when a booking is delted it's corresponding tickets would also be deleted
    ticketcode = models.UUIDField(default =uuid.uuid4) #uuid will generate a random code for each ticket. uuid4 is completely random
    status = models.CharField(max_length=10, choices=Status.choices, default="ACTIVE")
    def __str__(self):
            return f"{self.booking.user} has booked {self.booking.session.event.title}, the status of the ticket is {self.status}"