package ua.ztu.mapz.library.domain;

import java.time.*;
import java.util.*;
public final class Loan implements Renewable {
    private final UUID id=UUID.randomUUID();
    private final LocalDate issuedOn;
    private LocalDate dueOn;
    private LocalDate returnedOn;
    private int renewals;
    private final Reader reader;
    private final Copy copy;
    private final Librarian librarian;
    private final Clock clock;
    private Reservation reservation;
    Loan(Reader reader,Copy copy,Librarian librarian,Clock clock){
        this.reader=reader;this.copy=copy;this.librarian=librarian;this.clock=clock;
        issuedOn=LocalDate.now(clock);dueOn=issuedOn.plusDays(14);
    }
    public boolean canRenew(LocalDate on){
        synchronized(reader){synchronized(this){
            return returnedOn==null && renewals==0 && !on.isAfter(dueOn) && reader.eligible(on) && copy.circulating();
        }}
    }
    public boolean renew(int days){
        synchronized(reader){synchronized(this){
            if(days!=14 || !canRenew(LocalDate.now(clock)))return false;
            dueOn=dueOn.plusDays(days);renewals++;return true;
        }}
    }
    public void close(LocalDate on){
        synchronized(reader){synchronized(copy){synchronized(this){
            if(returnedOn!=null || on.isBefore(issuedOn))throw new TransitionRejectedException("Некоректне повернення");
            returnedOn=on;copy.setState(CopyState.AVAILABLE);
        }}}
    }
    public synchronized boolean overdue(LocalDate on){return returnedOn==null && on.isAfter(dueOn);}
    void reservation(Reservation value){if(reservation!=null)throw new IllegalStateException("Позичка вже має резерв");reservation=Objects.requireNonNull(value);}
    public Reservation reservation(){return reservation;}
    public UUID id(){return id;} public LocalDate issuedOn(){return issuedOn;} public LocalDate dueOn(){return dueOn;}
    public LocalDate returnedOn(){return returnedOn;} public int renewals(){return renewals;}
    public Reader reader(){return reader;} public Copy copy(){return copy;} public Librarian librarian(){return librarian;}
}
