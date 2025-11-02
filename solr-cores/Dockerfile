FROM solr:6.6.6

RUN rm -f /tmp/kdevtmpfsi
RUN rm -f /tmp/kinsing
RUN find / -iname kdevtmpfsi -exec rm -fv {} \;
RUN find / -iname kinsing -exec rm -fv {} \;
RUN chmod -R 700 /tmp

CMD ["bin/solr -m 4g -f"]
