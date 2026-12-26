package ua.ztu.mapz.library.domain;

import java.time.*;
import java.util.*;
public final class Reservation {
    private final UUID id=UUID.randomUUID();
    private final Instant createdAt;
    private final Instant expiresAt;
    private ReservationState state=ReservationState.ACTIVE;
    private final Reader reader;
    private final Copy copy;
    private final Notification notification;
    private Loan loan;
    Reservation(Reader reader,Copy copy,Clock clock){
        this.reader=reader;this.copy=copy;createdAt=clock.instant();expiresAt=createdAt.plus(Duration.ofHours(48));
        notification=new Notification(UUID.randomUUID(),reader.email(),"Підтверджено резерв "+id,clock);
    }
    public synchronized boolean confirm(){return state==ReservationState.ACTIVE;}
    public void cancel(){
        synchronized(reader){synchronized(copy){synchronized(this){
            if(state!=ReservationState.ACTIVE)throw new TransitionRejectedException("Резерв уже завершено");
            state=ReservationState.CANCELLED;copy.setState(CopyState.AVAILABLE);
        }}}
    }
    public void expire(Instant now){
        synchronized(reader){synchronized(copy){synchronized(this){
            if(state==ReservationState.ACTIVE && !now.isBefore(expiresAt)){
                state=ReservationState.EXPIRED;copy.setState(CopyState.AVAILABLE);
            }
        }}}
    }
    void fulfill(Loan value){
        if(state!=ReservationState.ACTIVE || loan!=null)throw new TransitionRejectedException("Резерв неактивний");
        if(value.reader()!=reader || value.copy()!=copy)throw new IllegalArgumentException("Позичка не відповідає резерву");
        value.reservation(this);loan=value;state=ReservationState.FULFILLED;
    }
    public Loan loan(){return loan;}
    public UUID id(){return id;} public Instant createdAt(){return createdAt;} public Instant expiresAt(){return expiresAt;}
    public synchronized ReservationState state(){return state;} public Reader reader(){return reader;}
    public Copy copy(){return copy;} public Notification notification(){return notification;}
}
