package ua.ztu.mapz.library;

import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import com.fasterxml.jackson.databind.*;
import org.junit.jupiter.api.*;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.web.servlet.context.ServletWebServerApplicationContext;
import ua.ztu.mapz.library.app.LibraryApp;
import ua.ztu.mapz.library.infrastructure.JdbcLibraryStore;
import static org.junit.jupiter.api.Assertions.*;

/** Справжні HTTP-запити до вбудованого сервера з ізольованою БД. */
class HttpApiTest {
    static ServletWebServerApplicationContext server;
    static String base;
    static final HttpClient client=HttpClient.newHttpClient();
    static final ObjectMapper json=new ObjectMapper();
    static final String reader=JdbcLibraryStore.DEMO_READER;
    @BeforeAll static void start(){
        server=(ServletWebServerApplicationContext)SpringApplication.run(LibraryApp.class,
            "--server.address=127.0.0.1","--server.port=0",
            "--spring.datasource.url=jdbc:h2:mem:httptest;MODE=PostgreSQL",
            "--library.worker-enabled=false","--logging.level.root=WARN");
        base="http://127.0.0.1:"+server.getWebServer().getPort();
    }
    @AfterAll static void stop(){if(server!=null)server.close();}
    JsonNode call(String path,String role,String body,int status)throws Exception{
        var builder=HttpRequest.newBuilder(URI.create(base+path)).timeout(Duration.ofSeconds(10))
            .header("X-Demo-Role",role).header("X-Reader-Id",reader);
        if(body!=null)builder.header("Content-Type","application/json").POST(HttpRequest.BodyPublishers.ofString(body));
        var response=client.send(builder.build(),HttpResponse.BodyHandlers.ofString());
        assertEquals(status,response.statusCode(),response.body());
        return json.readTree(response.body());
    }
    @Test @DisplayName("HTTP — каталог доступний відвідувачу, службові дані закриті")
    void visitor()throws Exception{
        assertEquals("UP",call("/health","VISITOR",null,200).path("status").asText());
        assertEquals(18,call("/api/editions","VISITOR",null,200).size());
        for(String path:new String[]{"audit","dashboard","readers","analytics","notifications","loans"})
            call("/api/"+path,"VISITOR",null,409);
        call("/api/reservations","UNKNOWN","{}",403);
    }
    @Test @DisplayName("HTTP — читач бачить власні записи та не має доступу до загального журналу")
    void readerScope()throws Exception{
        for(String path:new String[]{"reservations","notifications","loans"})
            for(JsonNode row:call("/api/"+path,"READER",null,200))assertEquals(reader,row.get("reader_id").asText());
        call("/api/dashboard","READER",null,409);
        call("/api/audit","READER",null,409);
        call("/api/reservations","READER","{\"readerId\":\"other\",\"copyId\":\"copy-52\",\"confirmed\":true}",403);
        assertTrue(call("/api/dashboard","LIBRARIAN",null,200).has("recentActivity"));
    }
    @Test @DisplayName("HTTP — обробка повідомлення та заборона повторної паузи")
    void noticeCommands()throws Exception{
        String req="{\"readerId\":\""+reader+"\",\"copyId\":\"copy-45\",\"confirmed\":true}";
        JsonNode pair=call("/api/reservations","READER",req,201);
        String url="/api/notifications/"+pair.get("notificationId").asText();
        call(url,"VISITOR",null,403);
        assertTrue(call(url+"/events","LIBRARIAN","{\"event\":\"PAUSE\"}",200).get("accepted").asBoolean());
        assertFalse(call(url+"/events","LIBRARIAN","{\"event\":\"PAUSE\"}",200).get("accepted").asBoolean());
        call(url+"/events","LIBRARIAN","{\"event\":\"RESUME\"}",200);
        call(url+"/events","READER","{\"event\":\"SEND\"}",400);
        call(url+"/process","ADMINISTRATOR","{}",200);
        assertEquals("SENT",call(url,"LIBRARIAN",null,200).get("state").asText());
        call("/api/reservations/"+pair.get("reservationId").asText()+"/cancel","READER","{}",200);
    }
    @Test @DisplayName("HTTP — позичка дозволяє одне продовження, журнал містить повернення")
    void loanLifecycle()throws Exception{
        String req="{\"readerId\":\""+reader+"\",\"copyId\":\"copy-49\"}";
        String id=call("/api/loans","LIBRARIAN",req,200).get("id").asText();
        String url="/api/loans/"+id;
        call(url+"/renew","READER","{}",200);
        call(url+"/renew","READER","{}",409);
        call(url+"/return","LIBRARIAN","{}",200);
        assertTrue(call("/api/audit","ADMINISTRATOR",null,200).toString().contains(id));
    }
    @Test @DisplayName("HTTP — вибір періоду аналітики та перевірка некоректного року")
    void analyticsPeriod()throws Exception{
        for(int days:new int[]{7,30,90})
            assertEquals(Math.min(days,14),call("/api/analytics?days="+days,"LIBRARIAN",null,200).get("daily").size());
        call("/api/analytics?days=3","LIBRARIAN",null,409);
        call("/api/editions","ADMINISTRATOR","{\"title\":\"А\",\"author\":\"Б\",\"category\":\"В\"}",409);
    }
}
