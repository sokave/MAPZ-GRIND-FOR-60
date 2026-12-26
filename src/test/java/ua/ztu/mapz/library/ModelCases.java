package ua.ztu.mapz.library;

import java.nio.file.*;
import java.util.*;
import com.fasterxml.jackson.databind.*;
import ua.ztu.mapz.library.domain.*;
import static org.junit.jupiter.api.Assertions.*;
final class ModelCases {
    static final ObjectMapper JSON=new ObjectMapper();
    static JsonNode data(){try{return JSON.readTree(Path.of(System.getProperty("model.dir"),"lab10_cases.json").toFile());}catch(Exception e){throw new IllegalStateException(e);}}
    static JsonNode find(String group,String id){for(JsonNode c:data().path(group))if(c.path("id").asText().equals(id))return c;throw new IllegalArgumentException(id);}
    static Map<String,Object> fields(Notification n){
        Notification.Snapshot s=n.snapshot();Map<String,Object> m=new HashMap<>();
        m.put("phase",s.phase().name());m.put("attempts",s.attempts());m.put("retryAt",s.retryAt()==null?null:s.retryAt().getEpochSecond()/60);
        m.put("resumeTo",s.resumeTo()==null?null:s.resumeTo().name());m.put("prepared",s.prepared());m.put("awaiting",s.awaiting());m.put("finished",s.finished());m.put("payload",s.payload());return m;
    }
    static void expect(JsonNode expected,Map<String,Object> actual,String label){
        expected.fields().forEachRemaining(e->{Object value=actual.get(e.getKey());JsonNode v=e.getValue();
            if(v.isNull())assertNull(value,label+" "+e.getKey());
            else if(v.isNumber())assertEquals(v.asLong(),((Number)value).longValue(),label+" "+e.getKey());
            else if(v.isBoolean())assertEquals(v.asBoolean(),value,label+" "+e.getKey());
            else assertEquals(v.asText(),value,label+" "+e.getKey());});
    }
    static Notification newNotice(MutableClock clock){return new Notification(UUID.randomUUID(),"reader@university.example","Підтвердження",clock);}
    static Notification drive(NotificationPhase target,MutableClock clock){
        Notification n=newNotice(clock);clock.minute(100);
        switch(target){case Queued:break;case Ready:n.prepare();break;case Paused:n.prepare();n.pause();break;
            case WaitingResult:n.prepare();n.send();break;case RetryWait:n.prepare();n.send();n.recordResult(1,false);break;
            case Sent:n.prepare();n.send();n.recordResult(1,true);break;}
        n.clearTrace();return n;
    }
}
