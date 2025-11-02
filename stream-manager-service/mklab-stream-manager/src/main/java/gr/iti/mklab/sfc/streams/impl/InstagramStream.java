package gr.iti.mklab.sfc.streams.impl;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import gr.iti.mklab.framework.Credentials;
import gr.iti.mklab.framework.common.domain.Source;
import gr.iti.mklab.framework.common.domain.config.Configuration;
import gr.iti.mklab.framework.retrievers.impl.InstagramRetriever;
import gr.iti.mklab.sfc.streams.Stream;
import gr.iti.mklab.sfc.streams.StreamException;
import gr.iti.mklab.sfc.streams.monitors.RateLimitsMonitor;

/**
 * Class responsible for setting up the connection to Instagram API for retrieving relevant Instagram content. 
 * Handles connection to Instagram API. 
 * 
 * @author rider
 */
public class InstagramStream extends Stream {
	
	public static Source SOURCE = Source.Instagram;
	
	private Logger  logger = LogManager.getLogger(InstagramStream.class);

	@Override
	public synchronized void open(Configuration config) throws StreamException {

		logger.info("#Instagram : Open stream");
		
		if (config == null) {
			logger.error("#Instagram : Config file is null.");
			return;
		}
		
		String Lusername 		= 	config.getParameter(KEY);
		String Lpassword 		= 	config.getParameter(SECRET);
		
		if (Lusername == null || Lpassword == null) {
			logger.error("#Instagram : Stream requires authentication");
			throw new StreamException("Stream requires authentication");
		}
		
		logger.info("Initialize Instagram Retriever for REST api");
	
		Credentials credentials = new Credentials();
		credentials.setKey(Lusername);
		credentials.setSecret(Lpassword);
		
		maxRequests = Integer.parseInt(config.getParameter(MAX_REQUESTS));
		timeWindow = Long.parseLong(config.getParameter(TIME_WINDOW));
		
		rateLimitsMonitor = new RateLimitsMonitor(maxRequests, timeWindow);
		retriever = new InstagramRetriever(credentials);	
	}
	
	@Override
	public String getName() {
		return SOURCE.name();
	}
}

