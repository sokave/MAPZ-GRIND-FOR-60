package ua.ztu.mapz.library.app;

import java.util.*;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.web.bind.annotation.*;
import org.springframework.http.*;
import ua.ztu.mapz.library.domain.*;
import ua.ztu.mapz.library.infrastructure.*;
import ua.ztu.mapz.library.application.*;
/** Демонстраційні ролі. X-Demo-Role — перемикач прототипу, не автентифікація. */
@RestController
public class PrototypeController {
    private final PrototypeStore p;private final JdbcLibraryStore core;private final NotificationWorker worker;
    public PrototypeController(PrototypeStore p,JdbcLibraryStore core,NotificationWorker worker){this.p=p;this.core=core;this.worker=worker;}
    private static String role(HttpServletRequest r){String v=r.getHeader("X-Demo-Role");return v!=null && Set.of("READER","LIBRARIAN","ADMINISTRATOR").contains(v)?v:"VISITOR";}
    private static String reader(HttpServletRequest r){String v=r.getHeader("X-Reader-Id");return v==null?JdbcLibraryStore.DEMO_READER:v;}
    private static boolean staff(HttpServletRequest r){return role(r).equals("LIBRARIAN")||role(r).equals("ADMINISTRATOR");}
    private static void require(boolean condition){if(!condition)throw new TransitionRejectedException("Операція недоступна для обраної ролі");}
    private static String actor(HttpServletRequest r){return role(r)+" · "+reader(r).substring(0,Math.min(8,reader(r).length()));}
    @GetMapping("/api/editions") public Object editions(){return p.editions();}
    @GetMapping("/api/copies") public Object copies(){return p.copies();}
    @GetMapping("/api/readers") public Object readers(HttpServletRequest r){require(staff(r));return p.readers();}
    @GetMapping("/api/reservations") public Object reservations(HttpServletRequest r){require(!role(r).equals("VISITOR"));return p.reservations().stream().filter(x->staff(r)||x.get("reader_id").equals(reader(r))).toList();}
    @GetMapping("/api/loans") public Object loans(HttpServletRequest r){require(!role(r).equals("VISITOR"));return p.loans().stream().filter(x->staff(r)||x.get("reader_id").equals(reader(r))).toList();}
    @GetMapping("/api/notifications") public Object notices(HttpServletRequest r){require(!role(r).equals("VISITOR"));return p.notices().stream().filter(x->staff(r)||x.get("reader_id").equals(reader(r))).toList();}
    @GetMapping("/api/dashboard") public Object dashboard(HttpServletRequest r){require(staff(r));return p.dashboard();}
    @GetMapping("/api/analytics") public Object analytics(@RequestParam(defaultValue="30") int days,HttpServletRequest r){require(staff(r));return p.analytics(days);}
    @GetMapping("/api/audit") public Object logs(HttpServletRequest r){require(staff(r));return p.logs();}
    @PostMapping("/api/loans") public Object issue(@RequestBody Map<String,String> input,HttpServletRequest r){require(staff(r));return p.issue(input.get("readerId"),input.get("copyId"),actor(r));}
    @PostMapping("/api/loans/{id}/return") public Object returnLoan(@PathVariable String id,HttpServletRequest r){require(staff(r));p.returnLoan(id,actor(r));return Map.of("ok",true);}
    @PostMapping("/api/loans/{id}/renew") public Object renew(@PathVariable String id,HttpServletRequest r){require(!role(r).equals("VISITOR"));return p.renew(id,reader(r),staff(r),actor(r));}
    @PostMapping("/api/reservations/{id}/cancel") public Object cancel(@PathVariable String id,HttpServletRequest r){require(!role(r).equals("VISITOR"));p.cancel(id,reader(r),staff(r),actor(r));return Map.of("ok",true);}
    @PostMapping("/api/reservations/expire") public Object expire(HttpServletRequest r){require(staff(r));return Map.of("expired",p.expire());}
    @PostMapping("/api/readers") public Object createReader(@RequestBody Map<String,Object> input,HttpServletRequest r){require(staff(r));return Map.of("id",p.saveReader(input,actor(r)));}
    @PutMapping("/api/readers/{id}") public Object updateReader(@PathVariable String id,@RequestBody Map<String,Object> input,HttpServletRequest r){require(staff(r));p.updateReader(id,input,actor(r));return Map.of("ok",true);}
    @PostMapping("/api/readers/{id}/block") public Object block(@PathVariable String id,@RequestBody Map<String,Boolean> input,HttpServletRequest r){require(role(r).equals("ADMINISTRATOR"));p.block(id,Boolean.TRUE.equals(input.get("blocked")),actor(r));return Map.of("ok",true);}
    @PostMapping("/api/readers/{id}/roles") public Object roles(@PathVariable String id,@RequestBody Map<String,List<String>> input,HttpServletRequest r){require(role(r).equals("ADMINISTRATOR"));p.roles(id,input.getOrDefault("roles",List.of()),actor(r));return Map.of("ok",true);}
    @PostMapping("/api/editions") public Object createEdition(@RequestBody Map<String,Object> input,HttpServletRequest r){require(staff(r));return Map.of("id",p.saveEdition(null,input,actor(r)));}
    @PutMapping("/api/editions/{id}") public Object updateEdition(@PathVariable String id,@RequestBody Map<String,Object> input,HttpServletRequest r){require(staff(r));return Map.of("id",p.saveEdition(id,input,actor(r)));}
    @PostMapping("/api/copies/{id}/withdraw") public Object withdraw(@PathVariable String id,HttpServletRequest r){require(staff(r));p.withdraw(id,actor(r));return Map.of("ok",true);}
    @GetMapping(value="/api/editions/{id}/download",produces="text/plain;charset=UTF-8") public ResponseEntity<String> download(@PathVariable String id,HttpServletRequest r){require(!role(r).equals("VISITOR"));return ResponseEntity.ok().header("Content-Disposition","attachment; filename=library-material.txt").body(p.download(id,reader(r),actor(r)));}
    @PostMapping("/api/notifications/{id}/process") public Object process(@PathVariable String id,HttpServletRequest r){require(staff(r));return core.processNotice(id,worker);}
    @ExceptionHandler(TransitionRejectedException.class) @ResponseStatus(HttpStatus.CONFLICT)
    public Map<String,String> rejected(TransitionRejectedException e,HttpServletRequest r){p.audit(actor(r),"OPERATION_REJECTED","Request",r.getRequestURI(),"REJECTED",e.getMessage());return Map.of("error",e.getMessage());}
    @ExceptionHandler({IllegalArgumentException.class,java.time.DateTimeException.class}) @ResponseStatus(HttpStatus.BAD_REQUEST)
    public Map<String,String> badInput(Exception e){return Map.of("error","Перевірте заповнення полів: "+e.getMessage());}
}
