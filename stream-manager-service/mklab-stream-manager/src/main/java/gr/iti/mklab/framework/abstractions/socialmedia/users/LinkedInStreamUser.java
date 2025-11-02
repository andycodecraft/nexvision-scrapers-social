package gr.iti.mklab.framework.abstractions.socialmedia.users;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;

import java.util.concurrent.TimeoutException;
import java.util.List;
import java.util.ArrayList;
import java.util.Iterator;

import org.json.simple.*;
import org.json.simple.parser.*;

import org.apache.logging.log4j.Logger;

import gr.iti.mklab.framework.common.domain.Source;
import gr.iti.mklab.framework.common.domain.StreamUser;
import gr.iti.mklab.framework.common.domain.Experience;
import gr.iti.mklab.framework.common.domain.Education;
import gr.iti.mklab.framework.common.domain.Interest;
import gr.iti.mklab.framework.common.domain.Recommendation;
import gr.iti.mklab.framework.common.domain.Connection;
import gr.iti.mklab.framework.common.domain.Skill;
import gr.iti.mklab.framework.common.domain.License;
import gr.iti.mklab.framework.common.domain.Endorsement;
import gr.iti.mklab.framework.common.domain.Volunteer;

/**
 * Class that holds the information of a linkedin user
 * 
 * @author manosetro
 * 
 */
public class LinkedInStreamUser extends StreamUser {

	/**
	 * 
	 */
	private static final long serialVersionUID = -6485573747686458937L;

	public LinkedInStreamUser(JSONObject user_json, Logger logger) {

		if (user_json == null)
			return;

		// Id
		id = Source.LinkedIn + "#" + (String)user_json.get("id");
		// The id of the user in the network
		userid = (String)user_json.get("id");
		// The name of the user
		name = (String)user_json.get("name");
		// The username of the user
		username = (String)user_json.get("username");
		// streamId
		source = Source.LinkedIn.toString();
		// The description of the user
		description = (String)user_json.get("description");
		// Profile picture of the user
		profileImage = (String)user_json.get("profileImage");
		
		//Page URL of the user
		pageUrl = (String)user_json.get("url");
		
		//Added by Andi start 2025.7.26
		headline = (String)user_json.get("headline");
		about = (String)user_json.get("about");
		// skill
		List<Skill> skillList = new ArrayList<>();
		if (user_json.get("skill") != null) {
			JSONArray skillArray = (JSONArray) user_json.get("skill");
			for (Object obj : skillArray) {
				JSONObject skillJson = (JSONObject) obj;

				Skill skillEntity = new Skill();
				skillEntity.setTitle((String) skillJson.get("title"));
				skillEntity.setSubtitle((String) skillJson.get("subtitle"));
				skillList.add(skillEntity);
			}
		}
		skill = skillList;
		//education
		List<Education> educationList = new ArrayList<>();
		if (user_json.get("education") != null) {
			JSONArray educationArray = (JSONArray) user_json.get("education");
			for (Object obj : educationArray) {
				JSONObject eduJson = (JSONObject) obj;

				Education eduEntity = new Education();
				eduEntity.setPeriod((String) eduJson.get("period"));
				eduEntity.setSchool((String) eduJson.get("school"));
				eduEntity.setSubtitle((String) eduJson.get("subtitle"));
				educationList.add(eduEntity);
			}
		}
		education = educationList;
		//experience
		List<Experience> experienceList = new ArrayList<>();
		if (user_json.get("experience") != null) {
			JSONArray experienceArray = (JSONArray) user_json.get("experience");
			for (Object obj : experienceArray) {
				JSONObject expJson = (JSONObject) obj;

				Experience expEntity = new Experience();
				expEntity.setSkill((String) expJson.get("skill"));
				expEntity.setPeriod((String) expJson.get("period"));
				expEntity.setPosition((String) expJson.get("position"));
				expEntity.setCompany((String) expJson.get("company"));
				expEntity.setDescription((String) expJson.get("description"));
				experienceList.add(expEntity);
			}
		}
		experience = experienceList;
		//interests
		List<Interest> interestList = new ArrayList<>();
		if (user_json.get("interest") != null) {
			JSONArray interestArray = (JSONArray) user_json.get("interest");
			for (Object obj : interestArray) {
				JSONObject intJson = (JSONObject) obj;

				Interest intEntity = new Interest();
				intEntity.setType((String) intJson.get("type"));
				intEntity.setName((String) intJson.get("name"));
				intEntity.setCount((String) intJson.get("count"));
				interestList.add(intEntity);
			}
		}
		interest = interestList;
		//connections
		List<Connection> connectionList = new ArrayList<>();
		if (user_json.get("connection") != null) {
			JSONArray connectionArray = (JSONArray) user_json.get("connection");
			for (Object obj : connectionArray) {
				JSONObject conJson = (JSONObject) obj;

				Connection conEntity = new Connection();
				conEntity.setType((String) conJson.get("type"));
				conEntity.setName((String) conJson.get("name"));
				conEntity.setHeadline((String) conJson.get("headline"));
				connectionList.add(conEntity);
			}
		}
		connection = connectionList;
		//license and certifications
		List<License> licenseList = new ArrayList<>();
		if (user_json.get("license") != null) {
			JSONArray licenseArray = (JSONArray) user_json.get("license");
			for (Object obj : licenseArray) {
				JSONObject objJson = (JSONObject) obj;

				License objEntity = new License();
				objEntity.setId((String) objJson.get("id"));
				objEntity.setTitle((String) objJson.get("title"));
				objEntity.setSubtitle((String) objJson.get("subtitle"));
				objEntity.setPeriod((String) objJson.get("period"));
				licenseList.add(objEntity);
			}
		}
		license = licenseList;
		//recommendations
		List<Recommendation> recommendationList = new ArrayList<>();
		if (user_json.get("recommendation") != null) {
			JSONArray recommendationArray = (JSONArray) user_json.get("recommendation");
			for (Object obj : recommendationArray) {
				JSONObject objJson = (JSONObject) obj;

				Recommendation objEntity = new Recommendation();
				objEntity.setType((String) objJson.get("type"));
				objEntity.setTitle((String) objJson.get("title"));
				objEntity.setSubtitle((String) objJson.get("subtitle"));
				objEntity.setDate((String) objJson.get("date"));
				objEntity.setContent((String) objJson.get("content"));
				recommendationList.add(objEntity);
			}
		}
		recommendation = recommendationList;
		//endorsements
		List<Endorsement> endorsementList = new ArrayList<>();
		if (user_json.get("endorsement") != null) {
			JSONArray endorsementArray = (JSONArray) user_json.get("endorsement");
			for (Object obj : endorsementArray) {
				JSONObject objJson = (JSONObject) obj;

				Endorsement objEntity = new Endorsement();
				objEntity.setSkill((String) objJson.get("skill"));
				objEntity.setName((String) objJson.get("name"));
				objEntity.setSubtitle((String) objJson.get("subtitle"));
				endorsementList.add(objEntity);
			}
		}
		endorsement = endorsementList;
		//volunteer experiences
		List<Volunteer> volunteerList = new ArrayList<>();
		if (user_json.get("volunteer") != null) {
			JSONArray volunteerArray = (JSONArray) user_json.get("volunteer");
			for (Object obj : volunteerArray) {
				JSONObject objJson = (JSONObject) obj;

				Volunteer objEntity = new Volunteer();
				objEntity.setPeriod((String) objJson.get("period"));
				objEntity.setCause((String) objJson.get("cause"));
				objEntity.setRole((String) objJson.get("role"));
				objEntity.setCompany((String) objJson.get("company"));
				objEntity.setDescription((String) objJson.get("description"));
				volunteerList.add(objEntity);
			}
		}
		volunteer = volunteerList;
		//Added by Andi end

		// url = user.getURL();
		
		// verified = user.isVerified();
		// listedCount = (long) user.getListedCount();
		
		// //Statuses of the user
		// items = user.getStatusesCount();
		// //Creation date of user's profile
		// Date date = user.getCreatedAt();
		// if(date != null) {
		// 	createdAt = new Date(date.getTime());
		// }
		
		// //Location
		// location = user.getLocation();
		// //Followers of the user
		// followers = (long) user.getFollowersCount();
		// //Friends of the user
		// friends =  (long) user.getFriendsCount();
		
		// favorities = user.getFavouritesCount();
		
		// timezone = user.getTimeZone();
	}
}
