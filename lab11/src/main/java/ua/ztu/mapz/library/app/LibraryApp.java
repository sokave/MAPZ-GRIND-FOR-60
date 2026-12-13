package ua.ztu.mapz.library.app;

import java.time.*;
import java.util.concurrent.*;
import javax.sql.DataSource;
import org.springframework.boot.*;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.scheduling.annotation.*;
import org.springframework.beans.factory.annotation.Value;
import ua.ztu.mapz.library.infrastructure.JdbcLibraryStore;
import ua.ztu.mapz.library.infrastructure.PrototypeStore;
import ua.ztu.mapz.library.application.*;
@SpringBootApplication(scanBasePackages="ua.ztu.mapz.library")
@EnableScheduling
public class LibraryApp {
    public static void main(String[] args){SpringApplication.run(LibraryApp.class,args);}
    @Bean Clock clock(){return Clock.systemUTC();}
    @Bean JdbcLibraryStore store(DataSource ds,Clock clock){JdbcLibraryStore s=new JdbcLibraryStore(ds,clock);s.initialize();return s;}
    @Bean PrototypeStore prototype(DataSource ds,Clock clock,JdbcLibraryStore core){
        PrototypeStore p=new PrototypeStore(ds,clock);p.initialize();
        org.springframework.jdbc.core.JdbcTemplate jdbc=new org.springframework.jdbc.core.JdbcTemplate(ds);
        core.additionalEligibility(reader->jdbc.queryForObject("SELECT COUNT(*) FROM loans WHERE reader_id=? AND returned_on IS NULL AND due_on<?",Integer.class,reader,java.sql.Date.valueOf(java.time.LocalDate.now(clock)))==0);
        core.noticeListener(n->p.audit("Система","NOTIFICATION_"+n.phase().name().toUpperCase(java.util.Locale.ROOT),"Notification",n.id().toString(),"SUCCESS","Спроба: "+n.snapshot().attempts()));
        return p;
    }
    @Bean NotificationWorker worker(Clock clock,@Value("${library.gateway-mode:demo-success}") String mode){
        if(!mode.equals("demo-success") && !mode.equals("demo-failure"))throw new IllegalArgumentException("Невідомий демонстраційний шлюз");
        MessageGateway gateway=command->CompletableFuture.completedFuture(mode.equals("demo-success"));
        NotificationWorker.Waiter waiter=due->{
            long ms=Duration.between(clock.instant(),due).toMillis();
            if(ms>0)try{Thread.sleep(ms);}catch(InterruptedException e){Thread.currentThread().interrupt();throw new IllegalStateException("Очікування перервано",e);}
        };
        return new NotificationWorker(gateway,waiter,DeliveryAttempt.REAL);
    }
    @Bean ExpirationTick expiration(PrototypeStore store){return new ExpirationTick(store);}
    public static final class ExpirationTick {
        private final PrototypeStore store;
        ExpirationTick(PrototypeStore store){this.store=store;}
        @Scheduled(fixedDelay=60000) public void release(){store.expire();}
    }
    @Bean WorkerTick tick(JdbcLibraryStore store,PrototypeStore prototype,NotificationWorker worker,@Value("${library.worker-enabled:false}") boolean enabled){return new WorkerTick(store,worker,enabled);}
    public static final class WorkerTick {
        private final JdbcLibraryStore store;private final NotificationWorker worker;private final boolean enabled;
        WorkerTick(JdbcLibraryStore s,NotificationWorker w,boolean e){store=s;worker=w;enabled=e;}
        @Scheduled(fixedDelayString="${library.poll-ms:1000}") public void poll(){if(enabled){store.recoverWaiting();store.processNext(worker);}}
    }
}
