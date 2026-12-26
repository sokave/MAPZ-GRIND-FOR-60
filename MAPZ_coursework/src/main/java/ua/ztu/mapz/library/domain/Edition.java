package ua.ztu.mapz.library.domain;

import java.net.URI;
import java.util.*;
import java.util.function.Supplier;
public final class Edition {
    private final UUID id;
    private final String title;
    private final String author;
    private final Set<String> keywords;
    private final URI fileUrl;
    private final boolean downloadAllowed;
    private final Supplier<byte[]> fileReader;
    private final List<Copy> copies=new ArrayList<>();
    private Catalogue catalogue;
    public Edition(UUID id,String title,String author,Set<String> keywords,URI fileUrl,
                   boolean downloadAllowed,Supplier<byte[]> fileReader){
        this.id=Objects.requireNonNull(id);this.title=Objects.requireNonNull(title);
        this.author=Objects.requireNonNull(author);this.keywords=Set.copyOf(keywords);
        this.fileUrl=fileUrl;this.downloadAllowed=downloadAllowed;this.fileReader=fileReader;
    }
    public String describe(){return title+" — "+author;}
    public byte[] download(){
        if(fileUrl==null || !downloadAllowed || fileReader==null)
            throw new TransitionRejectedException("Завантаження не дозволено");
        return fileReader.get().clone();
    }
    void attach(Copy c){copies.add(c);} void catalogue(Catalogue c){catalogue=c;}
    public UUID id(){return id;} public String title(){return title;} public String author(){return author;}
    public Set<String> keywords(){return keywords;} public URI fileUrl(){return fileUrl;}
    public boolean downloadAllowed(){return downloadAllowed;} public List<Copy> copies(){return List.copyOf(copies);}
    public Catalogue catalogue(){return catalogue;}
}
