package gr.iti.mklab.framework.abstractions.socialmedia.users;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;

import java.util.concurrent.TimeoutException;

import org.json.simple.*;
import org.json.simple.parser.*;

import org.apache.logging.log4j.Logger;

import gr.iti.mklab.framework.common.domain.Source;
import gr.iti.mklab.framework.common.domain.StreamUser;

/**
 * Class that holds the information of a instagram user
 * 
 * @author manosetro
 * 
 */
public class InstagramStreamUser extends StreamUser {

	/**
	 * 
	 */
	private static final long serialVersionUID = -6485573747686458937L;

	public InstagramStreamUser(JSONObject user_json, Logger logger) {

		if (user_json == null)
			return;

		// Id
		id = Source.Instagram + "#" + (String)user_json.get("id");
		// The id of the user in the network
		userid = (String)user_json.get("id");
		// The name of the user
		name = (String)user_json.get("name");
		// The username of the user
		username = (String)user_json.get("username");
		// streamId
		source = Source.Instagram.toString();
		// The description of the user
		description = (String)user_json.get("description");
		// Profile picture of the user
		profileImage = (String)user_json.get("profileImage");
		
		//Page URL of the user
		pageUrl = (String)user_json.get("url");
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
