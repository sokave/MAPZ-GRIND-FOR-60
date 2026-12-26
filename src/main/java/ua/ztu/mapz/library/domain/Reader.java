package ua.ztu.mapz.library.domain;

import java.time.*;
import java.util.*;
public final class Reader extends Person {
    private final LocalDate joinedOn;
    private boolean blocked;
    private final int reservationLimit=3;
    private final int loanLimit=5;
    private LibraryCard card;
    private final List<Reservation> reservations=new ArrayList<>();
    private final List<Loan> loans=new ArrayList<>();
    private final Clock clock;
    public Reader(UUID id,String name,String email,Clock clock){
        super(id,name,email,Set.of(Role.READER));this.clock=Objects.requireNonNull(clock);
        joinedOn=LocalDate.now(clock);
    }
    public synchronized LibraryCard activateCard(String number,LocalDate until){
        if(card!=null) throw new IllegalStateException("Квиток уже належить читачеві");
        card=new LibraryCard(this,number,until);return card;
    }
    public synchronized boolean eligible(LocalDate on){
        return !blocked && card!=null && card.isValid(on) && loans.stream().noneMatch(l->l.overdue(on));
    }
    public synchronized Reservation reserve(Copy c){
        Objects.requireNonNull(c);
        synchronized(c){
            if(!eligible(LocalDate.now(clock)) || activeReservations()>=reservationLimit || !c.isAvailable())
                throw new TransitionRejectedException("Бронювання не дозволено");
            Reservation r=new Reservation(this,c,clock);
            reservations.add(r);c.setState(CopyState.RESERVED);return r;
        }
    }
    public byte[] download(Edition e){
        if(!eligible(LocalDate.now(clock))) throw new TransitionRejectedException("Немає права доступу");
        return e.download();
    }
    public synchronized long activeReservations(){return reservations.stream().filter(r->r.state()==ReservationState.ACTIVE).count();}
    public synchronized List<Reservation> reservations(){return List.copyOf(reservations);}
    public synchronized List<Loan> loans(){return List.copyOf(loans);}
    void attachLoan(Loan loan){loans.add(loan);}
    public synchronized void block(boolean value){blocked=value;}
    public boolean blocked(){return blocked;} public int loanLimit(){return loanLimit;}
    public int reservationLimit(){return reservationLimit;} public LocalDate joinedOn(){return joinedOn;}
    public LibraryCard card(){return card;}
}
