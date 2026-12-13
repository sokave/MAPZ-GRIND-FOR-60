package ua.ztu.mapz.library.application;

import java.util.Objects;
/** Керування UC03 за BPMN №10. Залежності задають факти та виконують атомарний commit. */
public final class BookingProcess {
    public enum Code { SAVED, CONFLICT, DENIED, ERROR, REFUSED, CANCELLED }
    public record Commit(Code code,String reservationId,String notificationId){}
    public record Result(Code code,int mainAttempts,String reservationId,String notificationId){}
    public interface Port {
        boolean eligible();boolean available();boolean confirmed();Commit commit();boolean retryRequested();
        void confirmToReader(Commit committed);void signalWorker(Commit committed);
    }
    public Result execute(Port p){
        Objects.requireNonNull(p);int repeatCount=0,attempts=0;
        while(true){
            attempts++;
            if(!p.eligible() || !p.available())return new Result(Code.REFUSED,attempts,null,null);
            if(!p.confirmed())return new Result(Code.CANCELLED,attempts,null,null);
            Commit c=p.commit();
            switch(c.code()){
                case SAVED:
                    // Дві незалежні локальні дії. Порт надсилання не чекає результату провайдера.
                    p.confirmToReader(c);p.signalWorker(c);
                    return new Result(Code.SAVED,attempts,c.reservationId(),c.notificationId());
                case CONFLICT:
                    if(p.retryRequested() && repeatCount<2){repeatCount++;continue;}
                    return new Result(Code.CANCELLED,attempts,null,null);
                case DENIED:case ERROR:return new Result(c.code(),attempts,null,null);
                default:throw new IllegalArgumentException("Некоректний результат commit");
            }
        }
    }
}
