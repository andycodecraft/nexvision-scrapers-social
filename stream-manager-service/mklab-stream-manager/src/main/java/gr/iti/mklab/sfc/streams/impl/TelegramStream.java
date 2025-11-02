package gr.iti.mklab.sfc.streams.impl;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import gr.iti.mklab.framework.Credentials;
import gr.iti.mklab.framework.common.domain.Source;
import gr.iti.mklab.framework.common.domain.config.Configuration;
import gr.iti.mklab.framework.retrievers.impl.TelegramRetriever;
import gr.iti.mklab.sfc.streams.Stream;
import gr.iti.mklab.sfc.streams.StreamException;
import gr.iti.mklab.sfc.streams.monitors.RateLimitsMonitor;

/**
 * Class responsible for setting up the connection to Telegram API for retrieving relevant Telegram content. 
 * Handles connection to Telegram API. 
 * 
 * @author rider
 */
public class TelegramStream extends Stream {
	
	public static Source SOURCE = Source.Telegram;
	
	private Logger  logger = LogManager.getLogger(TelegramStream.class);

	@Override
	public synchronized void open(Configuration config) throws StreamException {

		logger.info("#Telegram : Open stream");
		
		if (config == null) {
			logger.error("#Telegram : Config file is null.");
			return;
		}
		
		String ApiId 		= 	config.getParameter(KEY);
		String ApiHash 		= 	config.getParameter(SECRET);
		String PhoneNumber	=	config.getParameter(CLIENT_ID);
		
		if (ApiId == null || ApiHash == null) {
			logger.error("#Telegram : Stream requires authentication");
			throw new StreamException("Stream requires authentication");
		}
		
		logger.info("Initialize Telegram Retriever for REST api");
	
		Credentials credentials = new Credentials();
		credentials.setKey(ApiId);
		credentials.setSecret(ApiHash);
		credentials.setClientId(PhoneNumber);
		
		maxRequests = Integer.parseInt(config.getParameter(MAX_REQUESTS));
		timeWindow = Long.parseLong(config.getParameter(TIME_WINDOW));
		
		rateLimitsMonitor = new RateLimitsMonitor(maxRequests, timeWindow);
		retriever = new TelegramRetriever(credentials);	
	}
	
	@Override
	public String getName() {
		return SOURCE.name();
	}
}

