package gr.iti.mklab.sfc.streams.impl;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import gr.iti.mklab.framework.Credentials;
import gr.iti.mklab.framework.common.domain.Source;
import gr.iti.mklab.framework.common.domain.config.Configuration;
import gr.iti.mklab.framework.retrievers.impl.LinkedInRetriever;
import gr.iti.mklab.sfc.streams.Stream;
import gr.iti.mklab.sfc.streams.StreamException;
import gr.iti.mklab.sfc.streams.monitors.RateLimitsMonitor;

/**
 * Class responsible for setting up the connection to LinkedIn API for retrieving relevant LinkedIn content. 
 * Handles connection to LinkedIn API. 
 * 
 * @author rider
 */
public class LinkedInStream extends Stream {
	
	public static Source SOURCE = Source.LinkedIn;
	
	private Logger  logger = LogManager.getLogger(LinkedInStream.class);

	@Override
	public synchronized void open(Configuration config) throws StreamException {

		logger.info("#LinkedIn : Open stream");
		
		if (config == null) {
			logger.error("#LinkedIn : Config file is null.");
			return;
		}
		
		String Lusername 		= 	config.getParameter(KEY);
		String Lpassword 		= 	config.getParameter(SECRET);
		
		if (Lusername == null || Lpassword == null) {
			logger.error("#LinkedIn : Stream requires authentication");
			throw new StreamException("Stream requires authentication");
		}
		
		logger.info("Initialize LinkedIn Retriever for REST api");
	
		Credentials credentials = new Credentials();
		credentials.setKey(Lusername);
		credentials.setSecret(Lpassword);
		
		maxRequests = Integer.parseInt(config.getParameter(MAX_REQUESTS));
		timeWindow = Long.parseLong(config.getParameter(TIME_WINDOW));
		
		rateLimitsMonitor = new RateLimitsMonitor(maxRequests, timeWindow);
		retriever = new LinkedInRetriever(credentials);	
	}
	
	@Override
	public String getName() {
		return SOURCE.name();
	}
}

