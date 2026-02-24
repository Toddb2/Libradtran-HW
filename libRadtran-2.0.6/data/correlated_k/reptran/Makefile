#
# Makefile for libRadtran's data/correlated_k/reptran directory
#
# Josef Gasteiger
# 
# copied from ../kratz - Makefile by Bernhard Mayer

TOPDIR = ../../../

srcdir = .


THISDIR = reptran

# include all data except fine and medium 
ALLDATA = $(wildcard *.cdf) channel_list.txt
EXCLUDE = $(wildcard *_fine.lookup.*.cdf) $(wildcard *_medium.lookup.*.cdf)
DATAFILES = $(filter-out $(EXCLUDE), $(ALLDATA))

DISTFILES = Makefile.in $(DATAFILES)

MYSTICDISTFILES = $(DISTFILES)

include $(TOPDIR)/Makeconf

all: 

dist: all
	ln $(DISTFILES) ../../../`cat ../../../.fname`/data/correlated_k/$(THISDIR)
.PHONY: dist

mystic-dist: all
	ln $(MYSTICDISTFILES) ../../../`cat ../../../.fname`/data/correlated_k/$(THISDIR)
.PHONY: mystic-dist

install: all
	$(MKPATH) $(datafiledir)/correlated_k/$(THISDIR)
	$(INSTALL_DATA) $(DATAFILES) $(datafiledir)/correlated_k/$(THISDIR)
.PHONY: install

clean:

mostlyclean: clean

distclean: clean
	rm -f Makefile config.status

realclean: distclean

Makefile: Makefile.in ../../../config.status
	cd ../../../; sh config.status

# Prevent GNU make v3 from overflowing arg limit on SysV.
.NOEXPORT:

# eof
