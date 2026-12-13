package ua.ztu.mapz.library.domain;

import java.time.*;
import java.util.*;
public final class Catalogue {
    private final UUID id;
    private final String title;
    private Instant updatedAt;
    private final Map<UUID,Edition> editions=new LinkedHashMap<>();
    private final Clock clock;
    public Catalogue(UUID id,String title,Clock clock){this.id=id;this.title=title;this.clock=clock;updatedAt=clock.instant();}
    public List<Edition> search(String q){
        String s=q.toLowerCase(Locale.ROOT);
        return editions.values().stream().filter(e->(e.describe()+e.keywords()).toLowerCase(Locale.ROOT).contains(s)).toList();
    }
    public void add(Edition e){
        if(e.catalogue()!=null && e.catalogue()!=this) throw new IllegalStateException("Видання вже в іншому каталозі");
        if(editions.putIfAbsent(e.id(),e)!=null) throw new IllegalArgumentException("Повторне видання");
        e.catalogue(this);updatedAt=clock.instant();
    }
    public void update(Edition e){
        if(!editions.containsKey(e.id())) throw new IllegalArgumentException("Невідоме видання");
        if(e.catalogue()!=null && e.catalogue()!=this) throw new IllegalStateException("Інший каталог");
        Edition previous=editions.put(e.id(),e);if(previous!=e)previous.catalogue(null);
        e.catalogue(this);updatedAt=clock.instant();
    }
    public UUID id(){return id;} public String title(){return title;} public Instant updatedAt(){return updatedAt;}
}
