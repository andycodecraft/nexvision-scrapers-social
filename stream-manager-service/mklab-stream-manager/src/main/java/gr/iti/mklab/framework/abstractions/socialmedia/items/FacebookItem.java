package gr.iti.mklab.framework.abstractions.socialmedia.items;

import gr.iti.mklab.framework.abstractions.socialmedia.users.FacebookStreamUser;
import gr.iti.mklab.framework.common.domain.Item;
import gr.iti.mklab.framework.common.domain.Location;
import gr.iti.mklab.framework.common.domain.MediaItem;
import gr.iti.mklab.framework.common.domain.Source;
import gr.iti.mklab.framework.common.domain.StreamUser;
import gr.iti.mklab.framework.common.domain.WebPage;

import org.apache.logging.log4j.Logger;
import org.apache.logging.log4j.LogManager;

import java.net.MalformedURLException;
import java.net.URL;
import java.util.ArrayList;
import java.util.Date;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import java.util.*;
import org.json.simple.*;
import org.json.simple.parser.*;

import org.apache.logging.log4j.Logger;
import org.apache.logging.log4j.LogManager;


/**
 * Class that holds the information of a facebook status
 * 
 * @author 	rider
 * 
 */
public class FacebookItem extends Item {
	
	/**
	 * 
	 */
	// private Logger  logger = LogManager.getLogger(FacebookItem.class);

	private static final long serialVersionUID = 1L;
	
	public FacebookItem() {
		
	}
	
	public FacebookItem(JSONObject json_item, Logger logger) {
		
		// logger.info("RIDER QUERY: FacebookItem/construct function");
		// logger.info(json_item);
		if (json_item == null) {
			// logger.info("RIDER QUERY: FacebookItem/construct finished with null1");
			return;
		}
		
		//Id
		id = Source.Facebook+"#"+(String)json_item.get("id");
		//SocialNetwork Name
		source = Source.Facebook.toString();
		//Timestamp of the creation of the tweet
		publicationTime = (long)json_item.get("publishedAt");
		// logger.info("RIDER QUERY: item publicationTime: " + publicationTime);

		JSONArray userlist_json = (JSONArray)json_item.get("users");
		if (userlist_json.size() == 0) {
			// logger.info("RIDER QUERY: FacebookItem/construct finished with null2, no user info");
			return;
		}
		streamUser = new FacebookStreamUser((JSONObject)userlist_json.get(0), LogManager.getLogger(FacebookStreamUser.class));
		uid = streamUser.getId();
		
		pageUrl = (String)json_item.get("url");
		// logger.info("RIDER QUERY: item pageUrl: " + pageUrl);
		
		// An indicator whether an Item id original, a shared instance of a previous Item or a comment on a previous Item
		original = true;
		
		//Title of the message
		title = (String)json_item.get("title");		
		// logger.info("RIDER QUERY: item title: " + title);

		language = null;
		// logger.info("RIDER QUERY: item language: " + language);
		
		// tags
		List<String> tagsList = new ArrayList<String>();
		if (json_item.get("tags") != null) {
			JSONArray tagsListJson = (JSONArray) json_item.get("tags");
			if (tagsListJson.size() > 0) {
				Iterator iterator = tagsListJson.iterator();
				while (iterator.hasNext()) {
					tagsList.add((String)iterator.next());
				}
			}
		}
		tags = tagsList.toArray(new String[tagsList.size()]);

		//User that are mentioned inside the tweet
		// UserMentionEntity[] userMentions = status.getUserMentionEntities();
		List<String> mentions = new ArrayList<String>();
		// for(UserMentionEntity userMention : userMentions) {
		// 	//String screenname = userMention.getScreenName();
		// 	String mentionedUserId = Source.Twitter + "#" + userMention.getId();
		// 	mentions.add(mentionedUserId);
		// }
		super.mentions = mentions.toArray(new String[mentions.size()]);
		// if(status.getInReplyToUserId() > 0) {
		// 	super.inReply = Source.Twitter + "#" + status.getInReplyToUserId();
			// logger.info("RIDER QUERY: item super.inReply: " + super.inReply);
		// }
		
		//Popularity
		if (json_item.get("likes") != null) likes = (long) json_item.get("likes");
		if (json_item.get("shares") != null) shares = (long) json_item.get("shares");
		if (json_item.get("comment") != null) comments = (long) json_item.get("comment");
		// logger.info("RIDER QUERY: item shares: " + shares);
		// logger.info("RIDER QUERY: item likes: " + likes);
		// logger.info("RIDER QUERY: comments likes: " + comments);
			
		//Location
		// GeoLocation geoLocation = status.getGeoLocation();
		// if (geoLocation != null) {
		// 	double latitude = status.getGeoLocation().getLatitude();
		// 	double longitude = status.getGeoLocation().getLongitude();
			
		// 	location = new Location(latitude, longitude);
		// }
		// Place place = status.getPlace();
		// if (place != null) { 
		// 	String placeName = place.getFullName();
		// 	String country = place.getCountry();
		// 	String city = place.getName();
		// 	if(location==null) {
		// 		location = new Location(placeName);
		// 	}
		// 	else {
		// 		location.setName(placeName);
		// 	}
		// 	if(city != null)
		// 		location.setCityName(city);
		// 	if(country != null)
		// 		location.setCountryName(country);
		// }
		
		//WebPages inside the tweet
		// URLEntity[] urlEntities = status.getURLEntities();
		Set<String> urls = new HashSet<String>();
		webPages = new ArrayList<WebPage>();
		
		// if (urlEntities != null) {
		// 	for (URLEntity urlEntity : urlEntities) {
				
		// 		String urlStr = urlEntity.getExpandedURL();
		// 		if (urlStr == null) {
		// 			urlStr = urlEntity.getURL();
		// 			if (urlStr == null) {
		// 				urlStr = urlEntity.getDisplayURL();
		// 			}
		// 		}
				
		// 		if(urlStr == null)
		// 			continue;
				
		// 		try {
		// 			urls.add(urlStr);
					
		// 			WebPage webPage = new WebPage(urlStr, id);
		// 			webPage.setSource(source);
		// 			webPage.setDate(new Date(publicationTime));
					
		// 			webPages.add(webPage);
		// 		} catch (Exception e) {
		// 			continue;
		// 		}	
				
		// 	}
		// }
		
		links = urls.toArray(new String[urls.size()]);
		// logger.info("RIDER QUERY: item links: " + links);
			
		//MediaItems inside the item
		JSONArray imagelist_json = (JSONArray)json_item.get("images");
		if (imagelist_json.size() > 0) {
			Iterator iterator = imagelist_json.iterator();
			while (iterator.hasNext()) {

				JSONObject image_json = (JSONObject)iterator.next();
				// logger.info(image_json);

				String mediaUrl = (String)image_json.get("url");
				URL temp_url;
				try {
					temp_url = new URL(mediaUrl);
				} catch (MalformedURLException e) {
					e.printStackTrace(System.out);
					continue;
				}

				MediaItem mediaItem = new MediaItem(temp_url);
				String mediaId = Source.Facebook + "#" + (String)image_json.get("id");
					
				//id
				mediaItem.setId(mediaId);
				//SocialNetwork Name
				mediaItem.setSource(source);
				//Reference
				mediaItem.setReference(id);
				//Type 
				mediaItem.setType("image");
				//Time of publication
				mediaItem.setPublicationTime(publicationTime);
				//Author
				if(streamUser != null) {
					mediaItem.setUser(streamUser);
					mediaItem.setUserId(streamUser.getId());
				}
				//PageUrl
				mediaItem.setPageUrl(pageUrl);
				//Thumbnail
				mediaItem.setThumbnail((String)image_json.get("url"));
				//Title
				mediaItem.setTitle(title);
				//Description
				mediaItem.setDescription(description);
				//Tags
				mediaItem.setTags(tags);
				//Popularity
				mediaItem.setLikes(likes);
				mediaItem.setShares(shares);
				//Location
				// mediaItem.setLocation(location);
				//Size
				// int width = (int)((long)image_json.get("width"));
				// int height = (int)((long)image_json.get("height"));
				// mediaItem.setSize(width, height);
				
				mediaItems.add(mediaItem);
				mediaIds.add(mediaId);
            }
		}

		//rider added 2021-5-24
		JSONArray reactlist_json = (JSONArray)json_item.get("reactions");
		if (reactlist_json.size() > 0) {
			Iterator iterator = reactlist_json.iterator();
			while (iterator.hasNext()) {

				JSONObject react_json = (JSONObject)iterator.next();

				StreamUser reactUser = new FacebookStreamUser(react_json, LogManager.getLogger(FacebookStreamUser.class));
				String reactId = reactUser.getId();
				
				reactUsers.add(reactUser);
				reactIds.add(reactId);
            }
		}
		
	
		// logger.info("RIDER QUERY: FacebookItem/construct finished");
	}
}

