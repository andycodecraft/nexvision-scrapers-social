package gr.iti.mklab.framework.common.domain;

import org.mongodb.morphia.annotations.Embedded;
import org.mongodb.morphia.annotations.Entity;

/**
*
* @author Manos Schinas - manosetro@iti.gr
* 
*/
@Entity(noClassnameStored = true)
@Embedded
public class Interest extends JSONable {
	
    private String type;
    private String name;
    private String count;

    public Interest() {
    	
    }
    
    public Interest(String type, String name, String count) {
        this.type = type;
        this.name = name;
        this.count = count;
    }
    
    public String getType() {
        return type;
    }

    public void setType(String type) {
        this.type = type;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public String getCount() {
        return count;
    }

    public void setCount(String count) {
        this.count = count;
    }

}
