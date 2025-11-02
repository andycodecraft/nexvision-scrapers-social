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
public class Volunteer extends JSONable {
	
    private String cause;
    private String period;
    private String role;
    private String company;
    private String description;

    public Volunteer() {
    	
    }
    
    public Volunteer(String cause, String period, String role, String company, String description) {
        this.cause = cause;
        this.period = period;
        this.role = role;
        this.company = company;
        this.description = description;
    }
    
    public String getCause() {
        return cause;
    }

    public void setCause(String cause) {
        this.cause = cause;
    }

    public String getPeriod() {
        return period;
    }

    public void setPeriod(String period) {
        this.period = period;
    }

    public String getRole() {
        return role;
    }

    public void setRole(String role) {
        this.role = role;
    }

    public String getCompany() {
        return company;
    }

    public void setCompany(String company) {
        this.company = company;
    }

    public String getDescription() {
        return description;
    }

    public void setDescription(String description) {
        this.description = description;
    }

}
