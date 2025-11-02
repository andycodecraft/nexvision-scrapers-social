package gr.iti.mklab.sfc.processors;

import java.util.List;
import java.util.ArrayList;
import java.io.FileReader;
import java.io.IOException;
import java.io.BufferedReader;
import java.io.InputStreamReader;

import gr.iti.mklab.framework.common.domain.Item;
import gr.iti.mklab.framework.common.domain.config.Configuration;

import com.restfb.util.StringUtils;
import com.cybozu.labs.langdetect.Detector;
import com.cybozu.labs.langdetect.DetectorFactory;
import com.cybozu.labs.langdetect.LangDetectException;


public class HateSpeechDetector extends Processor {

	private String tagHateSpeech = "HateSpeech";
	private String tagToxicSpeech = "ToxicSpeech";
	private String tagSentimentNegative = "SentimentNegative";
	private String tagSentimentPositive = "SentimentPositive";

	public HateSpeechDetector(Configuration configuration) {
		super(configuration);
		
	}

	@Override
	public void process(Item item) {
		
		if (item.getTitle() != null) {
			// detect hate speech
			String[] cmd = {
				"python",
				"/python-script/hate-speech-detector/client.py",
				"\"" + item.getTitle().replace("\"", "\\\"") + "\""
			};
			try {
				Process cmd_process = Runtime.getRuntime().exec(cmd);
				BufferedReader stdInput = new BufferedReader(new InputStreamReader(cmd_process.getInputStream()));
				cmd_process.waitFor();
				String s = null;
				String output = "";
				while ((s = stdInput.readLine()) != null) {
					output = output + s;
				}
				
				if (output.trim().equals("True")) {
					List<String> tagsList = new ArrayList<String>();
					if (item.getTags() != null) {
						for(String tag : item.getTags()) {
							tagsList.add(tag);
						}
					}
					tagsList.add(item.getSource() + ":" + tagHateSpeech);
					item.setTags(tagsList.toArray(new String[tagsList.size()]));
					// System.out.println("RIDER QUERY Hate speech detected. item id: " + item.getId());
				}
			}
			catch(IOException e) {
				e.printStackTrace(System.out);
			}
			catch(InterruptedException e) {
				e.printStackTrace(System.out);
			}

			// analyze sentimental class
			String[] cmd1 = {
				"python",
				"/python-script/sentiment-analyzer/client.py",
				"\"" + item.getTitle().replace("\"", "\\\"") + "\""
			};
			try {
				Process cmd_process1 = Runtime.getRuntime().exec(cmd1);
				BufferedReader stdInput1 = new BufferedReader(new InputStreamReader(cmd_process1.getInputStream()));
				cmd_process1.waitFor();
				String s1 = null;
				String output1 = "";
				while ((s1 = stdInput1.readLine()) != null) {
					output1 = output1 + s1;
				}
				
				if (output1.trim().equals("False")) {  // negative sentiment
					List<String> tagsList1 = new ArrayList<String>();
					if (item.getTags() != null) {
						for(String tag1 : item.getTags()) {
							tagsList1.add(tag1);
						}
					}
					tagsList1.add(tagSentimentNegative);
					item.setTags(tagsList1.toArray(new String[tagsList1.size()]));
					// System.out.println("RIDER QUERY Negative sentiment detected. item id: " + item.getId());
				}
				else if (output1.trim().equals("True")) {  // positive sentiment
					List<String> tagsList1 = new ArrayList<String>();
					if (item.getTags() != null) {
						for(String tag1 : item.getTags()) {
							tagsList1.add(tag1);
						}
					}
					tagsList1.add(tagSentimentPositive);
					item.setTags(tagsList1.toArray(new String[tagsList1.size()]));
					// System.out.println("RIDER QUERY Positive sentiment detected. item id: " + item.getId());
				}
			}
			catch(IOException e) {
				e.printStackTrace(System.out);
			}
			catch(InterruptedException e) {
				e.printStackTrace(System.out);
			}

			// detect toxic speech
			String[] cmd2 = {
				"python",
				"/python-script/toxic-speech-detector/client.py",
				"\"" + item.getTitle().replace("\"", "\\\"") + "\""
			};
			try {
				Process cmd_process2 = Runtime.getRuntime().exec(cmd2);
				BufferedReader stdInput2 = new BufferedReader(new InputStreamReader(cmd_process2.getInputStream()));
				cmd_process2.waitFor();
				String s2 = null;
				String output2 = "";
				while ((s2 = stdInput2.readLine()) != null) {
					output2 = output2 + s2;
				}
				
				if (output2.trim().equals("True")) {
					List<String> tagsList2 = new ArrayList<String>();
					if (item.getTags() != null) {
						for(String tag : item.getTags()) {
							tagsList2.add(tag);
						}
					}
					tagsList2.add(item.getSource() + ":" + tagToxicSpeech);
					item.setTags(tagsList2.toArray(new String[tagsList2.size()]));
					// System.out.println("RIDER QUERY Toxic speech detected. item id: " + item.getId());
				}
			}
			catch(IOException e) {
				e.printStackTrace(System.out);
			}
			catch(InterruptedException e) {
				e.printStackTrace(System.out);
			}
		}
	}

}
