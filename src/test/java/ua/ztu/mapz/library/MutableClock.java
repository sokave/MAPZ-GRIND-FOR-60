package ua.ztu.mapz.library;

import java.time.*;
public final class MutableClock extends Clock {
    private Instant now;
    public MutableClock(Instant initial){now=initial;}
    public void set(Instant value){now=value;}
    public void minute(long value){now=Instant.EPOCH.plusSeconds(value*60);}
    public void until(Instant due){if(now.isBefore(due))now=due;}
    public ZoneId getZone(){return ZoneOffset.UTC;}
    public Clock withZone(ZoneId zone){return this;}
    public Instant instant(){return now;}
}
