package ua.ztu.mapz.library.infrastructure;

import java.sql.*;
import java.time.*;
import java.util.*;
import javax.sql.DataSource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.dao.*;
import ua.ztu.mapz.library.domain.*;
import ua.ztu.mapz.library.application.*;
import static ua.ztu.mapz.library.application.BookingProcess.Code.*;
public final class JdbcLibraryStore {
    public static final String DEMO_READER="00000000-0000-0000-0000-000000000001";
    private final JdbcTemplate db;
    private final TransactionTemplate tx;
    private final Clock clock;
    private final Runnable beforeNotification;
    private java.util.function.Consumer<Notification> noticeListener=n->{};
    public void noticeListener(java.util.function.Consumer<Notification> listener){noticeListener=listener;}
    public JdbcLibraryStore(DataSource ds,Clock clock){this(ds,clock,()->{});}
    public JdbcLibraryStore(DataSource ds,Clock clock,Runnable beforeNotification){
        db=new JdbcTemplate(ds);tx=new TransactionTemplate(new DataSourceTransactionManager(ds));
        this.clock=clock;this.beforeNotification=beforeNotification;
    }
    public void initialize(){
        for(String sql:List.of(
          "CREATE TABLE IF NOT EXISTS readers(id VARCHAR(36) PRIMARY KEY,name VARCHAR(200) NOT NULL,email VARCHAR(200) NOT NULL,valid_until DATE NOT NULL,blocked BOOLEAN NOT NULL,overdue BOOLEAN NOT NULL)",
          "CREATE TABLE IF NOT EXISTS copies(id VARCHAR(60) PRIMARY KEY,title VARCHAR(200) NOT NULL,state VARCHAR(20) NOT NULL)",
          "CREATE TABLE IF NOT EXISTS reservations(id VARCHAR(36) PRIMARY KEY,reader_id VARCHAR(36) NOT NULL REFERENCES readers(id),copy_id VARCHAR(60) NOT NULL REFERENCES copies(id),created_at TIMESTAMP NOT NULL,expires_at TIMESTAMP NOT NULL,state VARCHAR(20) NOT NULL)",
          "CREATE TABLE IF NOT EXISTS active_reservations(copy_id VARCHAR(60) PRIMARY KEY REFERENCES copies(id),reservation_id VARCHAR(36) UNIQUE NOT NULL REFERENCES reservations(id),reader_id VARCHAR(36) NOT NULL REFERENCES readers(id))",
          "CREATE TABLE IF NOT EXISTS notifications(id VARCHAR(36) PRIMARY KEY,reservation_id VARCHAR(36) UNIQUE NOT NULL REFERENCES reservations(id),recipient VARCHAR(200) NOT NULL,message_text VARCHAR(500) NOT NULL,phase VARCHAR(30) NOT NULL,attempts BIGINT NOT NULL CHECK(attempts>=0),retry_at TIMESTAMP,history VARCHAR(30),prepared BOOLEAN NOT NULL,awaiting BOOLEAN NOT NULL,finished BOOLEAN NOT NULL,CHECK((phase='RetryWait' AND retry_at IS NOT NULL) OR (phase<>'RetryWait' AND retry_at IS NULL)),CHECK((phase='Paused' AND history IS NOT NULL) OR (phase<>'Paused' AND history IS NULL)))")) db.execute(sql);
        db.execute("CREATE TABLE IF NOT EXISTS notification_timers(notice_id VARCHAR(36) PRIMARY KEY REFERENCES notifications(id) ON DELETE CASCADE,started_at TIMESTAMP NOT NULL)");
        if(db.queryForObject("SELECT COUNT(*) FROM readers",Integer.class)==0){
            db.update("INSERT INTO readers VALUES(?,?,?,?,?,?)",DEMO_READER,"Демонстраційний читач","reader@university.example",java.sql.Date.valueOf(LocalDate.now(clock).plusYears(1)),false,false);
            for(int i=1;i<=8;i++)db.update("INSERT INTO copies VALUES(?,?,?)","copy-"+i,"Моделювання програмного забезпечення · примірник "+i,"AVAILABLE");
        }
    }
    public List<Map<String,Object>> catalogue(){return db.queryForList("SELECT id,title,state FROM copies ORDER BY id");}
    public boolean healthy(){return db.queryForObject("SELECT 1",Integer.class)==1;}
    private java.util.function.Predicate<String> additionalEligibility=r->true;
    public void additionalEligibility(java.util.function.Predicate<String> check){additionalEligibility=check;}
    public boolean eligible(String reader){
        return db.queryForObject("SELECT COUNT(*) FROM readers WHERE id=? AND blocked=FALSE AND overdue=FALSE AND valid_until>=?",Integer.class,reader,java.sql.Date.valueOf(LocalDate.now(clock)))==1
          && db.queryForObject("SELECT COUNT(*) FROM active_reservations WHERE reader_id=?",Integer.class,reader)<3 && additionalEligibility.test(reader);
    }
    public boolean available(String copy){return db.queryForObject("SELECT COUNT(*) FROM copies WHERE id=? AND state='AVAILABLE'",Integer.class,copy)==1;}
    public BookingProcess.Commit reserve(String reader,String copy){
        try{return tx.execute(status->{
            if(db.queryForList("SELECT id FROM readers WHERE id=? FOR UPDATE",reader).isEmpty())return new BookingProcess.Commit(DENIED,null,null);
            if(db.queryForList("SELECT id FROM copies WHERE id=? FOR UPDATE",copy).isEmpty() || !available(copy))return new BookingProcess.Commit(CONFLICT,null,null);
            if(!eligible(reader))return new BookingProcess.Commit(DENIED,null,null);
            String r=UUID.randomUUID().toString(),n=UUID.randomUUID().toString();Instant now=clock.instant();
            String email=db.queryForObject("SELECT email FROM readers WHERE id=?",String.class,reader);
            db.update("INSERT INTO reservations VALUES(?,?,?,?,?,?)",r,reader,copy,Timestamp.from(now),Timestamp.from(now.plus(Duration.ofHours(48))),"ACTIVE");
            db.update("INSERT INTO active_reservations VALUES(?,?,?)",copy,r,reader);
            db.update("UPDATE copies SET state='RESERVED' WHERE id=?",copy);
            beforeNotification.run();
            db.update("INSERT INTO notifications VALUES(?,?,?,?,?,?,?,?,?,?,?)",n,r,email,"Підтверджено резерв "+r,"Queued",0L,null,null,false,false,false);
            return new BookingProcess.Commit(SAVED,r,n);
        });}catch(DataIntegrityViolationException e){return new BookingProcess.Commit(CONFLICT,null,null);}
        catch(RuntimeException e){return new BookingProcess.Commit(ERROR,null,null);}
    }
    private Notification map(ResultSet r,int row) throws SQLException{
        Timestamp due=r.getTimestamp("retry_at");String h=r.getString("history");
        return Notification.restore(UUID.fromString(r.getString("id")),r.getString("recipient"),r.getString("message_text"),clock,
          new Notification.Snapshot(NotificationPhase.valueOf(r.getString("phase")),r.getLong("attempts"),due==null?null:due.toInstant(),
            h==null?null:NotificationPhase.valueOf(h),r.getBoolean("prepared"),r.getBoolean("awaiting"),r.getBoolean("finished"),true));
    }
    public Notification load(String id){return db.queryForObject("SELECT * FROM notifications WHERE id=?",this::map,id);}
    private void save(Notification n){
        Notification.Snapshot s=n.snapshot();
        db.update("UPDATE notifications SET phase=?,attempts=?,retry_at=?,history=?,prepared=?,awaiting=?,finished=? WHERE id=?",
          s.phase().name(),s.attempts(),s.retryAt()==null?null:Timestamp.from(s.retryAt()),s.resumeTo()==null?null:s.resumeTo().name(),s.prepared(),s.awaiting(),s.finished(),n.id().toString());
        if(s.awaiting()){
            if(db.queryForObject("SELECT COUNT(*) FROM notification_timers WHERE notice_id=?",Integer.class,n.id().toString())==0)db.update("INSERT INTO notification_timers VALUES(?,?)",n.id().toString(),Timestamp.from(clock.instant()));
        }else db.update("DELETE FROM notification_timers WHERE notice_id=?",n.id().toString());
        noticeListener.accept(n);
    }
    public boolean event(String id,NotificationEvent event,long attempt,boolean ok,Instant at){
        return tx.execute(status->{Notification n=db.queryForObject("SELECT * FROM notifications WHERE id=? FOR UPDATE",this::map,id);
            boolean accepted=n.fire(event,attempt,ok,at);if(accepted)save(n);return accepted;});
    }
    public int recoverWaiting(){
        return tx.execute(status->{
            List<Notification> overdue=db.query("SELECT n.* FROM notifications n JOIN notification_timers t ON t.notice_id=n.id WHERE n.phase='WaitingResult' AND t.started_at<=? FOR UPDATE SKIP LOCKED",this::map,Timestamp.from(clock.instant().minusSeconds(30)));
            for(Notification n:overdue){n.recordResult(n.snapshot().attempts(),false);save(n);}
            return overdue.size();
        });
    }
    public NotificationWorker.Result processNotice(String id,NotificationWorker worker){
        return tx.execute(status->{Notification n=db.queryForObject("SELECT * FROM notifications WHERE id=? FOR UPDATE",this::map,id);return worker.process(n,this::save);});
    }
    public NotificationWorker.Result processNext(NotificationWorker worker){
        return tx.execute(status->{
            List<Notification> work=db.query("SELECT * FROM notifications WHERE phase IN ('Queued','Ready') OR (phase='RetryWait' AND retry_at<=?) ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED",this::map,Timestamp.from(clock.instant()));
            if(work.isEmpty())return new NotificationWorker.Result(NotificationWorker.Status.NOT_READY,0);
            return worker.process(work.getFirst(),this::save);
        });
    }
    public Map<String,Integer> counts(){return Map.of("reservations",db.queryForObject("SELECT COUNT(*) FROM reservations",Integer.class),
        "notifications",db.queryForObject("SELECT COUNT(*) FROM notifications",Integer.class),
        "active",db.queryForObject("SELECT COUNT(*) FROM active_reservations",Integer.class));}
}
