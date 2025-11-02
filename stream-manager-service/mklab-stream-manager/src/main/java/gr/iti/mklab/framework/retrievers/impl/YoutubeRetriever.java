package gr.iti.mklab.framework.retrievers.impl;

import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.HashSet;
import java.util.Map.Entry;
import java.util.Optional;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.util.HashMap;
import java.util.concurrent.TimeoutException;

import java.io.*;
import java.util.*;
import org.json.simple.*;
import org.json.simple.parser.*;

import org.apache.commons.lang3.StringUtils;
import org.apache.logging.log4j.Logger;
import org.apache.logging.log4j.LogManager;


import gr.iti.mklab.framework.Credentials;
import gr.iti.mklab.framework.abstractions.socialmedia.items.YoutubeItem;

import gr.iti.mklab.framework.common.domain.Item;
import gr.iti.mklab.framework.common.domain.Location;
import gr.iti.mklab.framework.common.domain.MediaItem;
import gr.iti.mklab.framework.common.domain.StreamUser;
import gr.iti.mklab.framework.common.domain.feeds.AccountFeed;
import gr.iti.mklab.framework.common.domain.feeds.GroupFeed;
import gr.iti.mklab.framework.common.domain.feeds.KeywordsFeed;
import gr.iti.mklab.framework.common.domain.feeds.LocationFeed;
import gr.iti.mklab.framework.common.domain.feeds.Feed;
import gr.iti.mklab.framework.retrievers.Response;
import gr.iti.mklab.framework.retrievers.Retriever;

/**
 * Class responsible for retrieving Youtube content based on keywords, youtube
 * users or locations The retrieval process takes place through Youtube API
 * 
 * @author rider
 */
public class YoutubeRetriever extends Retriever {

    private Logger logger = LogManager.getLogger(YoutubeRetriever.class);

    private String Loutput_keyword = "/tmp/out-youtube-keyword.json";
    private String Loutput_account = "/tmp/out-youtube-account.json";
    private String Loutput_location = "/tmp/out-youtube-location.json";

    public YoutubeRetriever(Credentials credentials) {
        super(credentials);

        logger.info("RIDER REPORT: YoutubeRetriever construct function");
		
    }

    @Override
    public Response retrieveKeywordsFeed(KeywordsFeed feed, Integer requests) throws Exception {
        logger.info("RIDER REPORT: YoutubeRetriever/retrieveKeywordsFeed function");

        List<Item> items = new ArrayList<Item>();

        int numberOfRequests = 0;

        Date sinceDate = new Date(feed.getSinceDate());
        // logger.info("RIDER QUERY: feed.getSinceDate()=" + feed.getSinceDate());
        String label = feed.getLabel();

        List<String> keywords = feed.getKeywords();
		if(keywords == null || keywords.isEmpty()) {
			// logger.error("#Youtube : No keywords feed");
			Response response = getResponse(items, numberOfRequests);
			return response;
		}

        String textQuery = StringUtils.join(keywords, " ");

        // logger.info("RIDER QUERY: " + textQuery + " ::::: " + label);

        String Lperiod = "24h";
        if (System.currentTimeMillis() - feed.getSinceDate() > 24l*3600000l) {
            Lperiod = "month";
        } 
        
        JSONParser parser = new JSONParser();

        for(String Lkeyword : keywords) {
            
            // delete output file
            try {
                String[] pre_cmd = {
                    "rm",
                    Loutput_keyword
                };
                Process pre_cmd_process = Runtime.getRuntime().exec(pre_cmd);
                pre_cmd_process.waitFor();
            }
            catch(Exception e) {
                logger.info(e.getMessage());
            }

            // python /python-script/youtube/grab_keyword.py "covid" "month" "out.json"
            String[] cmd = {
                "python",
                "/python-script/youtube/grab_keyword.py",
                "\"" + Lkeyword + "\"",
                Lperiod,
				Loutput_keyword
            };
            logger.info("RIDER QUERY: Running cmd: " + StringUtils.join(cmd, " "));
            Process cmd_process = Runtime.getRuntime().exec(cmd);
            cmd_process.waitFor();
                        
            // load json from file
            JSONArray json_items = (JSONArray)parser.parse(new FileReader(Loutput_keyword));
            Iterator iterator = json_items.iterator();
            while (iterator.hasNext()) {

                Item youtubeItem = new YoutubeItem((JSONObject)iterator.next(), LogManager.getLogger(YoutubeItem.class));
                if(label != null) {
                    youtubeItem.addLabel(label);
                }
                items.add(youtubeItem);
            }
        }
			
		Response response = getResponse(items, numberOfRequests);
		return response;
	}

	@Override
	public Response retrieveAccountFeed(AccountFeed feed, Integer requests)
			throws Exception {
		logger.info("RIDER REPORT: YoutubeRetriever/retrieveAccountFeed function");

		List<Item> items = new ArrayList<Item>();

		int numberOfRequests = 0;

		Date sinceDate = new Date(feed.getSinceDate());
		// logger.info("RIDER QUERY: feed.getSinceDate()=" + feed.getSinceDate());
		String label = feed.getLabel();

		String screenName = feed.getUsername();
		if(feed.getId() == null && screenName == null) {
			logger.error("Uid and Username is null for feed [" + feed + "]");
			Response response = getResponse(items, numberOfRequests);
			return response;
		}
		
		String uid = feed.getId();
		logger.info("Retrieve timeline for user @" + screenName + " (" + uid + ")");
		JSONParser parser = new JSONParser();

		// delete output file
		try {
			String[] pre_cmd = {
				"rm",
				Loutput_account
			};
			Process pre_cmd_process = Runtime.getRuntime().exec(pre_cmd);
			pre_cmd_process.waitFor();
		}
		catch(Exception e) {
			logger.info(e.getMessage());
		}

		// python /python-script/youtube/grab_account.py "100010003411415"
		String[] cmd = {
			"python",
			"/python-script/youtube/grab_account.py",
			"\"" + uid + "\"",
			Loutput_account
		};
		logger.info("RIDER QUERY: Running cmd: " + StringUtils.join(cmd, " "));
		Process cmd_process = Runtime.getRuntime().exec(cmd);
		cmd_process.waitFor();
					
		// load json from file
		JSONArray json_items = (JSONArray)parser.parse(new FileReader(Loutput_account));
		Iterator iterator = json_items.iterator();
		while (iterator.hasNext()) {

			Item youtubeItem = new YoutubeItem((JSONObject)iterator.next(), LogManager.getLogger(YoutubeItem.class));
			if(label != null) {
				youtubeItem.addLabel(label);
			}
			items.add(youtubeItem);
		}
			
		Response response = getResponse(items, numberOfRequests);
		return response;	
	}

	@Override
	public Response retrieveLocationFeed(LocationFeed feed, Integer requests)
			throws Exception {
		logger.info("RIDER REPORT: YoutubeRetriever/retrieveLocationFeed function");

		List<Item> items = new ArrayList<Item>();

		int numberOfRequests = 0;

		Date sinceDate = new Date(feed.getSinceDate());
		// logger.info("RIDER QUERY: feed.getSinceDate()=" + feed.getSinceDate());
		String label = feed.getLabel();
		
		Location location = feed.getLocation();
		if(location == null) {
			logger.error("Location is null for feed [" + feed + "]");
			Response response = getResponse(items, numberOfRequests);
			return response;
		}
		
		String center_lat = String.valueOf(location.getLatitude());
		String center_lon = String.valueOf(location.getLongitude());
		String radius = String.valueOf(location.getRadius());
		JSONParser parser = new JSONParser();

		// delete output file
		try {
			String[] pre_cmd = {
				"rm",
				Loutput_location
			};
			Process pre_cmd_process = Runtime.getRuntime().exec(pre_cmd);
			pre_cmd_process.waitFor();
		}
		catch(Exception e) {
			logger.info(e.getMessage());
		}

		String[] cmd = {
			"python",
			"/python-script/youtube/grab_location.py",
			center_lat,
			center_lon,
			radius,
			Loutput_location
		};
		logger.info("RIDER QUERY: Running cmd: " + StringUtils.join(cmd, " "));
		Process cmd_process = Runtime.getRuntime().exec(cmd);
		cmd_process.waitFor();
					
		// load json from file
		JSONArray json_items = (JSONArray)parser.parse(new FileReader(Loutput_location));
		Iterator iterator = json_items.iterator();
		while (iterator.hasNext()) {

			Item youtubeItem = new YoutubeItem((JSONObject)iterator.next(), LogManager.getLogger(YoutubeItem.class));
			if(label != null) {
				youtubeItem.addLabel(label);
			}
			items.add(youtubeItem);
		}
			
		Response response = getResponse(items, numberOfRequests);
		return response;	
	}

	@Override
	public Response retrieveGroupFeed(GroupFeed feed, Integer maxRequests) {
		logger.info("RIDER REPORT: YoutubeRetriever/retrieveGroupFeed function");
		return null;
	}

	@Override
	public StreamUser getStreamUser(String uid) {
		logger.info("RIDER REPORT: YoutubeRetriever/getStreamUser function");
		return null;
	}

	@Override
	public MediaItem getMediaItem(String id) {
		logger.info("RIDER REPORT: YoutubeRetriever/getMediaItem function");
		return null;
	}

	@Override
	public Item getItem(String id) {
		logger.info("RIDER REPORT: YoutubeRetriever/getItem function");
		return null;
	}

	@Override
	public List<Item> getItemComments(Item item, long since) {
		logger.info("RIDER REPORT: YoutubeRetriever/getItemComments function");
		return null;
	}

	public static void main(String...args) throws Exception {
		
		Credentials credentials = new Credentials ();
		credentials.setKey("");
		credentials.setSecret("");
		
		YoutubeRetriever retriever = new YoutubeRetriever(credentials);
	
		Date since = new Date(System.currentTimeMillis() - 30l*24l*3600000l);
		
		Location location = new Location(35.300117, 24.74926909999994, 50.);
		LocationFeed feed = new LocationFeed("1", location, since.getTime(), "Youtube");

		Response response = retriever.retrieve(feed);
		
		for(Item item : response.getItems()) {
			System.out.println(item.toString());
		}
		
		/*
		List<String> keywords = new ArrayList<String>();
		keywords.add("(bbc AND bias)");
		keywords.add("(bbc AND impartial)");
		keywords.add("(bbc AND partisan)");
		keywords.add("(bbc AND left AND wing)");
		keywords.add("(bbc AND right AND wing)");
		
		KeywordsFeed feed = new KeywordsFeed("1", keywords, since.getTime(), "Twitter");
		
		Response response = retriever.retrieve(feed, 10);
		for(Item item : response.getItems()) {
			System.out.println(item.getTitle().replaceAll("\n", " "));
			System.out.println(new Date(item.getPublicationTime()));
			System.out.println("From: " + item.getStreamUser().getUsername());
			System.out.println("==============================================");
		}
		
		retriever.printAvailableReq();
		*/
	}

}
