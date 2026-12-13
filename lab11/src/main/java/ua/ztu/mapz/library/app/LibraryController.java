package ua.ztu.mapz.library.app;

import java.time.*;
import java.util.*;
import org.springframework.web.bind.annotation.*;
import org.springframework.http.*;
import org.springframework.dao.EmptyResultDataAccessException;
import ua.ztu.mapz.library.domain.*;
import ua.ztu.mapz.library.application.BookingProcess;
import ua.ztu.mapz.library.infrastructure.JdbcLibraryStore;
@RestController
public class LibraryController {
    private final JdbcLibraryStore store;
    private final ua.ztu.mapz.library.infrastructure.PrototypeStore prototype;
    public LibraryController(JdbcLibraryStore store,ua.ztu.mapz.library.infrastructure.PrototypeStore prototype){this.store=store;this.prototype=prototype;}
    @GetMapping("/health") public Map<String,Object> health(){return Map.of("status",store.healthy()?"UP":"DOWN");}
    @GetMapping("/api/catalogue") public List<Map<String,Object>> catalogue(){return prototype.editions();}
    public record ReserveRequest(String readerId,String copyId,boolean confirmed){}
    @PostMapping("/api/reservations") public ResponseEntity<BookingProcess.Result> reserve(@RequestBody ReserveRequest request,jakarta.servlet.http.HttpServletRequest http){
        String role=java.util.Objects.requireNonNullElse(http.getHeader("X-Demo-Role"),"VISITOR");
        String identity=java.util.Objects.requireNonNullElse(http.getHeader("X-Reader-Id"),JdbcLibraryStore.DEMO_READER);
        if(!Set.of("ADMINISTRATOR","LIBRARIAN","READER").contains(role) || (role.equals("READER")&&!identity.equals(request.readerId())))return ResponseEntity.status(HttpStatus.FORBIDDEN).build();
        if(request.copyId()==null || request.readerId()==null)throw new IllegalArgumentException("Потрібні читач і примірник");
        BookingProcess.Result result=new BookingProcess().execute(new BookingProcess.Port(){
            public boolean eligible(){return store.eligible(request.readerId());}
            public boolean available(){return store.available(request.copyId());}
            public boolean confirmed(){return request.confirmed();}
            public BookingProcess.Commit commit(){return store.reserve(request.readerId(),request.copyId());}
            public boolean retryRequested(){return false;}
            public void confirmToReader(BookingProcess.Commit c){} // Номер повертається в HTTP-відповіді.
            public void signalWorker(BookingProcess.Commit c){} // Збережений запис підбирає окремий планувальник.
        });
        HttpStatus status=switch(result.code()){
            case SAVED->HttpStatus.CREATED;case ERROR->HttpStatus.INTERNAL_SERVER_ERROR;
            case REFUSED,DENIED->HttpStatus.FORBIDDEN;default->HttpStatus.CONFLICT;};
        prototype.audit(role,"RESERVATION_"+result.code(),"Reservation",result.reservationId(),result.code()==BookingProcess.Code.SAVED?"SUCCESS":"REJECTED","Примірник: "+request.copyId());
        return ResponseEntity.status(status).body(result);
    }
    @GetMapping("/api/notifications/{id}") public Map<String,Object> notice(@PathVariable String id,jakarta.servlet.http.HttpServletRequest http){
        String role=http.getHeader("X-Demo-Role");
        if(!"ADMINISTRATOR".equals(role)&&!"LIBRARIAN".equals(role))throw new org.springframework.web.server.ResponseStatusException(HttpStatus.FORBIDDEN);
        Notification n=store.load(id);return Map.of("id",n.id(),"state",n.state(),"snapshot",n.snapshot());
    }
    public record EventRequest(NotificationEvent event,long attempt,boolean ok,Instant at){}
    @PostMapping("/api/notifications/{id}/events") public Map<String,Object> event(@PathVariable String id,@RequestBody EventRequest request,jakarta.servlet.http.HttpServletRequest http){
        String role=http.getHeader("X-Demo-Role");if(!"ADMINISTRATOR".equals(role)&&!"LIBRARIAN".equals(role))throw new IllegalArgumentException("Потрібна роль працівника");
        if(request.event()==null || request.event()==NotificationEvent.SEND || request.event()==NotificationEvent.RECORD_RESULT)
            throw new IllegalArgumentException("Транспортними подіями керує воркер");
        return Map.of("accepted",store.event(id,request.event(),request.attempt(),request.ok(),request.at()));
    }
    @ExceptionHandler(EmptyResultDataAccessException.class) @ResponseStatus(HttpStatus.NOT_FOUND)
    public Map<String,String> missing(){return Map.of("error","Запис не знайдено");}
    @ExceptionHandler(IllegalArgumentException.class) @ResponseStatus(HttpStatus.BAD_REQUEST)
    public Map<String,String> badInput(IllegalArgumentException e){return Map.of("error",e.getMessage());}
}
