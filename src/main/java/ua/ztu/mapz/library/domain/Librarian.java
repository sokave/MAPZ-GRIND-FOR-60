package ua.ztu.mapz.library.domain;

import java.time.*;
import java.util.*;
public final class Librarian extends Person {
    private final String staffCode;
    private final String desk;
    private boolean active=true;
    private final Clock clock;
    public Librarian(UUID id,String name,String email,String staffCode,String desk,Clock clock){
        super(id,name,email,Set.of(Role.LIBRARIAN));this.staffCode=staffCode;this.desk=desk;this.clock=clock;
    }
    public Loan issue(Reader r,Copy c){
        synchronized(r){synchronized(c){
            if(!active || !r.eligible(LocalDate.now(clock)) || r.loans().stream().filter(l->l.returnedOn()==null).count()>=r.loanLimit()
                || !c.circulating() || (c.state()!=CopyState.AVAILABLE && c.state()!=CopyState.RESERVED))
                throw new TransitionRejectedException("Видачу відхилено");
            Reservation reservation=null;
            if(c.state()==CopyState.RESERVED){
                reservation=r.reservations().stream().filter(x->x.copy()==c && x.state()==ReservationState.ACTIVE
                    && clock.instant().isBefore(x.expiresAt())).findFirst().orElseThrow(()->new TransitionRejectedException("Чужий або прострочений резерв"));
            }
            Loan loan=new Loan(r,c,this,clock);if(reservation!=null)reservation.fulfill(loan);r.attachLoan(loan);c.setState(CopyState.LOANED);return loan;
        }}
    }
    public void acceptReturn(Loan l){
        if(!active)throw new TransitionRejectedException("Працівник неактивний");l.close(LocalDate.now(clock));
    }
    public String staffCode(){return staffCode;} public String desk(){return desk;} public boolean active(){return active;}
}
