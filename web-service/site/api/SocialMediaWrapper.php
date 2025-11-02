<?php
/**
 * Created by PhpStorm.
 * User: manosetro
 * Date: 12/16/15
 * Time: 11:51 AM
 */

require "vendor/autoload.php";

use Abraham\TwitterOAuth\TwitterOAuth;
use MetzWeb\Instagram\Instagram;

class SocialMediaWrapper {
    function __construct() {

        $ini = parse_ini_file('credentials.ini', true);

        if(isset($ini['Google'])) {
            $this->googleClient = new Google_Client();
            $this->googleClient->setApplicationName($ini['Google']['applicationName']);
            $this->googleClient->setDeveloperKey($ini['Google']['developerKey']);

            $this->plus = new Google_Service_Plus($this->googleClient);
            $this->youtube = new Google_Service_YouTube($this->googleClient);
        }

        if(isset($ini['Facebook'])) {
            $this->fb = new Facebook\Facebook(
                [
                    'app_id' => $ini['Facebook']['app_id'],
                    'app_secret' => $ini['Facebook']['app_secret'],
                    'default_graph_version' => 'v7.0',
                    'default_access_token' => $ini['Facebook']['app_id'] . "|" . $ini['Facebook']['app_secret']
                ]
            );
        }

        if(isset($ini['Instagram'])) {
            $this->instagram = new Instagram(
                [
                    'apiKey' => $ini['Instagram']['apiKey'],
                    'apiSecret' => $ini['Instagram']['apiSecret'],
                    'apiCallback' => 'YOUR_APP_CALLBACK'
                ]
            );
        }

        if(isset($ini['Twitter'])) {
            $this->twitter = new TwitterOAuth(
                $ini['Twitter']['apikey'],
                $ini['Twitter']['apiSecret'],
                $ini['Twitter']['accessToken'],
                $ini['Twitter']['accessTokenSecret']);
        }

    }

    public function search($username, $source, $detail="") {
    
        if($source == 'Twitter') {
            return $this->searchTwitter($username, $detail);
        }

        if($source == 'GooglePlus') {
            return $this->searchGooglePlus($username, $detail);
        }

        if($source == 'Youtube') {
            return $this->searchYoutube($username, $detail);
        }

        if($source == 'Facebook') {
            return $this->searchFacebook($username, $detail);
        }

        if($source == 'Instagram') {
            return $this->searchInstagram($username, $detail);
        }

        if($source == 'LinkedIn') {
            return $this->searchLinkedIn($username, $detail);
        }

        if($source == 'Tiktok') {
            return $this->searchTiktok($username, $detail);
        }

        return array();

    }

    // ========================== TWITTER =====================================

    public function searchTwitter($q, $detail="") {

        $param = array('q' => $q);
        if ($detail != "") $param['detail'] = $detail;
        $url = 'http://proxy-balancer/twitter/search_user?'.http_build_query($param);
        ini_set('default_socket_timeout', 1200); // reset socket timeout
        $response = file_get_contents($url);
        $json_array=json_decode($response,true); 
        
        $data = array_map(
            function($entry) {
                return array(
                    'id' =>  $entry["id"],
                    'username' =>  $entry["username"],
                    'name' => $entry["name"],
                    'description' => $entry["description"],
                    'link' => $entry["url"],
                    'profileImage' => $entry["profileImage"],
                    'source' => 'LinkedIn'
                );
            }, $json_array
        );

        return $data;
    }

    // ========================== INSTAGRAM =====================================

    public function searchInstagram($q, $detail="") {

        $param = array('q' => $q);
        if ($detail != "") $param['detail'] = $detail;
        $url = 'http://proxy-balancer/instagram/search_user?'.http_build_query($param);
        ini_set('default_socket_timeout', 1200); // reset socket timeout
        $response = file_get_contents($url);
        $json_array=json_decode($response,true); 

        $data = array_map(
            function($entry) {
                return array(
                    'id' =>  $entry["id"],
                    'username' =>  $entry["username"],
                    'name' => $entry["full_name"],
                    'link' =>  "http://instagram.com/".$entry["username"],
                    'profileImage' => $entry["profile_picture"],
                    'source' => 'Instagram'
                );
            }, $json_array
        );

        return $data;
    }

    // ========================== LINKEDIN =====================================

    public function searchLinkedIn($q, $detail="") {

        $param = array('q' => $q);
        if ($detail != "") $param['detail'] = $detail;
        $url = 'http://proxy-balancer/linkedin/search_user?'.http_build_query($param);
        ini_set('default_socket_timeout', 1200); // reset socket timeout
        $response = file_get_contents($url);
        $json_array=json_decode($response,true); 
        
        $data = array_map(
            function($entry) {
                return array(
                    'id' =>  $entry["id"],
                    'username' =>  $entry["username"],
                    'name' => $entry["name"],
                    'description' => $entry["description"],
                    'link' =>  "https://www.linkedin.com/in/".$entry["username"],
                    'profileImage' => ($entry["profileImage"] != "") ? $entry["profileImage"] : "/static/hasource/imgs/linkedin-bg.jpg",
                    'source' => 'LinkedIn'
                );
            }, $json_array
        );

        return $data;
    }

    // ========================== TIKTOK =====================================

    public function searchTiktok($q, $detail="") {

        $param = array('q' => $q);
        if ($detail != "") $param['detail'] = $detail;
        $url = 'http://proxy-balancer/tiktok/search_user?'.http_build_query($param);
        ini_set('default_socket_timeout', 1200); // reset socket timeout
        $response = file_get_contents($url);
        $json_array=json_decode($response,true); 
        
        $data = array_map(
            function($entry) {
                return array(
                    'id' =>  $entry["id"],
                    'username' =>  $entry["username"],
                    'name' => $entry["name"],
                    'description' => $entry["description"],
                    'link' =>  "https://www.tiktok.com/@".$entry["username"],
                    'profileImage' => $entry["profileImage"],
                    'source' => 'Tiktok'
                );
            }, $json_array
        );

        return $data;
    }

    // ========================== FACEBOOK =====================================

    public function searchFacebook($q, $detail="") {
        
        $param = array('q' => $q);
        if ($detail != "") $param['detail'] = $detail;
        $url = 'http://proxy-balancer/facebook/search_user?'.http_build_query($param);
        ini_set('default_socket_timeout', 1200); // reset socket timeout
        $response = file_get_contents($url);
        $json_array=json_decode($response,true); 
        
        $data = array_map(
            function($entry) {
                return array(
                    'id' =>  $entry["id"],
                    'username' =>  $entry["username"],
                    'name' => $entry["name"],
                    'description' => $entry["description"],
                    'link' =>  $entry["url"],
                    'profileImage' => $entry["profileImage"],
                    'source' => 'Facebook'
                );
            }, $json_array
        );

        return $data;
        // try {
        //     if($this->fb == null) {
        //         return array();
        //     }

        //     $fields = 'id,name,username,description,link,cover,picture,engagement,is_verified,location';
        //     $response = $this->fb->get("/search?q=$q&fields=$fields&type=page&limit=20");

        //     $body = $response->getDecodedBody();
        //     $data = $body['data'];

        //     $data = array_map(
        //         function($page) {
        //             $page['source'] = 'Facebook';
        //             if(isset( $page['cover'])) {
        //                 $page['coverImage'] = $page['cover']['source'];
        //                 unset($page['cover']);
        //             }

        //             $page['profileImage'] = $page['picture']['data']['url'];
        //             unset($page['picture']);

        //             $page['verified'] = $page['is_verified'];
        //             unset($page['is_verified']);

        //             $page['likes'] = $page['engagement']['count'];
        //             unset($page['engagement']);

        //             if(!isset( $page['description'])) {
        //                 $page['description'] = "";
        //             }

        //             if(!isset( $page['username'])) {
        //                 $page['username'] = $page['name'];
        //             }

        //             return $page;
        //         }, $data);

        //     return $data;

        // } catch(Facebook\Exceptions\FacebookResponseException $e) {
        //     return array('trace' => $e->getTrace());
        // } catch(Facebook\Exceptions\FacebookSDKException $e) {
        //     return array('trace' => $e->getTrace());
        // }
    }

    public function getFacebookPage($page_id) {

        if($this->fb == null) {
            return array();
        }

        $fields = 'id,name,username,description,link,cover,picture,likes,is_verified';
        $page = $this->fb->get("/$page_id?fields=$fields");

        return $page;
    }

    // ========================== YOUTUBE =====================================

    public function searchYoutube($q, $detail="") {
        if($this->youtube == null) {
            return array();
        }

        $searchResponse = $this->youtube->search->listSearch('id,snippet',
            array(
                'type' => 'channel',
                'q' => $q,
                'maxResults' => 20
            )
        );

        $channels = array();
        foreach ($searchResponse['items'] as $searchResult) {
            $channels[]= array(
                'id' => $searchResult['id']['channelId'],
                'username' => isset($searchResult['snippet']['customUrl'])?$searchResult['snippet']['customUrl']:$searchResult['snippet']['title'],
                'name' => $searchResult['snippet']['title'],
                'description' => $searchResult['snippet']['description'],
                'url' => "https://www.youtube.com/channel/" . $searchResult['id']['channelId'],
                'source' => 'Youtube',
                'profileImage' => $searchResult['snippet']['thumbnails']['default']['url']
            );
        }
        return $channels;
    }

    public function getYoutubeChannel($channel_id) {
        if($this->youtube == null) {
            return array();
        }

        $response = $this->youtube->channels->listChannels("id,snippet,statistics",
            array(
                'id' => $channel_id
            )
        );

        foreach ($response['items'] as $result) {

            $channel = array(
                'id' => $result['id'],
                'username' => isset($result['snippet']['customUrl'])?$result['snippet']['customUrl']:$result['snippet']['title'],
                'name' => $result['snippet']['title'],
                'description' => $result['snippet']['description'],
                'viewCount' => $result['statistics']['viewCount'],
                'commentCount' => $result['statistics']['commentCount'],
                'subscriberCount' => $result['statistics']['subscriberCount'],
                'videoCount' => $result['statistics']['videoCount'],
                'link' => isset($result['snippet']['customUrl'])?"https://www.youtube.com/c/".$result['snippet']['customUrl']:"https://www.youtube.com/channel/" . $result['id'],
                'profileImage' => $result['snippet']['thumbnails']['default']['url'],
                'source' => 'Youtube'
            );
            return $channel;
        }

        return array();
    }

    // ========================== GOOGLE PLUS =====================================

    public function searchGooglePlus($q, $detail="") {
        if($this->plus == null) {
            return array();
        }

        $optParams = array('maxResults' => 20);
        $results = $this->plus->people->search($q, $optParams);

        $users = array();
        foreach ( $results['items'] as $result ) {
            $url = $result['url'];
            $uName = str_replace("https://plus.google.com/+", "", $url);
            if(0 === strpos($uName, 'http')) {
                $uName = $result['displayName'];
            }

            $users[]= array(
                'id' => $result['id'],
                'username' => $uName,
                'name' => $result['displayName'],
                'url' => $url,
                'source' => 'GooglePlus',
                'profileImage' => $result['image']['url']
            );
        }

        return $users;
    }

    public function getGooglePlusAccount($user_id) {

        if($this->plus == null) {
            return array();
        }

        $optParams = array('fields' => "displayName,id,image,isPlusUser,language,currentLocation,name,nickname,plusOneCount,tagline,url,urls,verified,circledByCount,aboutMe,image/url");
        $result = $this->plus->people->get($user_id, $optParams);

        $user = array(
            'id' => $result['id'],
            'username' => isset($result['nickname'])?$result['nickname']:$result['displayName'],
            'name' => $result['displayName'],
            'link' => $result['url'],
            'source' => 'GooglePlus',
            'description' => $result['aboutMe'],
            'profileImage' => $result['image']['url'],
            'plusOneCount' => isset($result['plusOneCount'])?$result['plusOneCount']:0,
            'circledByCount' => isset($result['circledByCount'])?$result['circledByCount']:0,
            'verified' => $result['verified'],
            'language' => isset($result['language'])?$result['language']:null,
            'location' => isset($result['currentLocation'])?$result['currentLocation']:null
        );

        return $user;

    }


    // rider added 2021-5-16
    public function search_location($q, $location, $source) {

        if($source == 'Facebook') {
            $param = array();
            $param['q'] = $q;
            $param['location'] = $location;
            $url = 'http://proxy-balancer/facebook/search_location?'.http_build_query($param);
            ini_set('default_socket_timeout', 1200); // reset socket timeout
            $response = file_get_contents($url);
            $json_array=json_decode($response,true); 
            
            $data = array_map(
                function($entry) {
                    return array(
                        'id' =>  $entry["id"],
                        'name' => $entry["name"],
                        'image' => $entry["image"],
                        'source' => 'Facebook'
                    );
                }, $json_array
            );

            return $data;
        }

        if($source == 'Instagram') {
            $param = array();
            $param['q'] = $q;
            $param['location'] = $location;
            $url = 'http://proxy-balancer/instagram/search_location?'.http_build_query($param);
            ini_set('default_socket_timeout', 1200); // reset socket timeout
            $response = file_get_contents($url);
            $json_array=json_decode($response,true); 
            
            $data = array_map(
                function($entry) {
                    return array(
                        'id' =>  $entry["id"],
                        'name' => $entry["name"],
                        'image' => $entry["image"],
                        'source' => 'Instagram'
                    );
                }, $json_array
            );

            return $data;
        }

        return array();

    }


    // rider added 2023-11-4
    public function search_hashtag($q, $source) {

        if($source == 'Amazon') {
            $param = array();
            $param['prefix'] = $q;
            $url = 'https://completion.amazon.com/api/2017/suggestions?limit=11&'.http_build_query($param).'&suggestion-type=WIDGET&suggestion-type=KEYWORD&page-type=Search&alias=aps&site-variant=desktop&version=3&event=onfocuswithsearchterm&mid=ATVPDKIKX0DER';
            ini_set('default_socket_timeout', 1200); // reset socket timeout
            $response = file_get_contents($url);
            $json_array=json_decode($response,true); 
            
            $data = array_map(
                function($entry) {
                    return array(
                        'suggestion' => $entry["value"],
                        'source' => 'Amazon'
                    );
                }, $json_array['suggestions']
            );

            return $data;
        }

        return array();

    }

}
