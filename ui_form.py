# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'form.ui'
##
## Created by: Qt User Interface Compiler version 6.11.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QComboBox, QLineEdit, QListWidget,
    QListWidgetItem, QProgressBar, QPushButton, QSizePolicy,
    QTabWidget, QTextEdit, QWidget)

class Ui_Widget(object):
    def setupUi(self, Widget):
        if not Widget.objectName():
            Widget.setObjectName(u"Widget")
        Widget.resize(679, 330)
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(Widget.sizePolicy().hasHeightForWidth())
        Widget.setSizePolicy(sizePolicy)
        Widget.setMinimumSize(QSize(679, 330))
        icon = QIcon()
        icon.addFile(u"C:/Users/macvu/Downloads/y.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        Widget.setWindowIcon(icon)
        Widget.setAutoFillBackground(False)
        self.tabWidget = QTabWidget(Widget)
        self.tabWidget.setObjectName(u"tabWidget")
        self.tabWidget.setGeometry(QRect(0, 0, 671, 321))
        self.tab_single = QWidget()
        self.tab_single.setObjectName(u"tab_single")
        self.lineEdit_url = QLineEdit(self.tab_single)
        self.lineEdit_url.setObjectName(u"lineEdit_url")
        self.lineEdit_url.setGeometry(QRect(10, 10, 541, 21))
        self.btn_paste = QPushButton(self.tab_single)
        self.btn_paste.setObjectName(u"btn_paste")
        self.btn_paste.setGeometry(QRect(560, 10, 101, 21))
        self.comboBox_format = QComboBox(self.tab_single)
        self.comboBox_format.setObjectName(u"comboBox_format")
        self.comboBox_format.setGeometry(QRect(560, 70, 101, 21))
        self.comboBox_quality = QComboBox(self.tab_single)
        self.comboBox_quality.setObjectName(u"comboBox_quality")
        self.comboBox_quality.setGeometry(QRect(560, 100, 101, 21))
        self.btn_download = QPushButton(self.tab_single)
        self.btn_download.setObjectName(u"btn_download")
        self.btn_download.setGeometry(QRect(560, 150, 101, 31))
        self.progressBar = QProgressBar(self.tab_single)
        self.progressBar.setObjectName(u"progressBar")
        self.progressBar.setGeometry(QRect(560, 130, 101, 16))
        self.progressBar.setValue(24)
        self.lineEdit_path = QLineEdit(self.tab_single)
        self.lineEdit_path.setObjectName(u"lineEdit_path")
        self.lineEdit_path.setGeometry(QRect(10, 40, 541, 21))
        self.btn_browse = QPushButton(self.tab_single)
        self.btn_browse.setObjectName(u"btn_browse")
        self.btn_browse.setGeometry(QRect(560, 40, 101, 21))
        self.btn_clear = QPushButton(self.tab_single)
        self.btn_clear.setObjectName(u"btn_clear")
        self.btn_clear.setGeometry(QRect(560, 230, 101, 31))
        self.textEdit_display = QTextEdit(self.tab_single)
        self.textEdit_display.setObjectName(u"textEdit_display")
        self.textEdit_display.setGeometry(QRect(10, 70, 541, 221))
        self.btn_stopdownload = QPushButton(self.tab_single)
        self.btn_stopdownload.setObjectName(u"btn_stopdownload")
        self.btn_stopdownload.setGeometry(QRect(560, 190, 101, 31))
        self.tabWidget.addTab(self.tab_single, "")
        self.tab_playlist = QWidget()
        self.tab_playlist.setObjectName(u"tab_playlist")
        self.lineEdit_playlist_url = QLineEdit(self.tab_playlist)
        self.lineEdit_playlist_url.setObjectName(u"lineEdit_playlist_url")
        self.lineEdit_playlist_url.setGeometry(QRect(10, 10, 541, 21))
        self.btn_playlist_paste = QPushButton(self.tab_playlist)
        self.btn_playlist_paste.setObjectName(u"btn_playlist_paste")
        self.btn_playlist_paste.setGeometry(QRect(560, 10, 101, 21))
        self.btn_playlist_fetch = QPushButton(self.tab_playlist)
        self.btn_playlist_fetch.setObjectName(u"btn_playlist_fetch")
        self.btn_playlist_fetch.setGeometry(QRect(560, 70, 101, 21))
        self.listWidget_videos = QListWidget(self.tab_playlist)
        self.listWidget_videos.setObjectName(u"listWidget_videos")
        self.listWidget_videos.setGeometry(QRect(10, 70, 351, 221))
        self.comboBox_playlist_quality = QComboBox(self.tab_playlist)
        self.comboBox_playlist_quality.setObjectName(u"comboBox_playlist_quality")
        self.comboBox_playlist_quality.setGeometry(QRect(560, 130, 101, 21))
        self.comboBox_playlist_format = QComboBox(self.tab_playlist)
        self.comboBox_playlist_format.setObjectName(u"comboBox_playlist_format")
        self.comboBox_playlist_format.setGeometry(QRect(560, 100, 101, 21))
        self.lineEdit_playlist_path = QLineEdit(self.tab_playlist)
        self.lineEdit_playlist_path.setObjectName(u"lineEdit_playlist_path")
        self.lineEdit_playlist_path.setGeometry(QRect(10, 40, 541, 21))
        self.btn_playlist_browse = QPushButton(self.tab_playlist)
        self.btn_playlist_browse.setObjectName(u"btn_playlist_browse")
        self.btn_playlist_browse.setGeometry(QRect(560, 40, 101, 21))
        self.progressBar_playlist = QProgressBar(self.tab_playlist)
        self.progressBar_playlist.setObjectName(u"progressBar_playlist")
        self.progressBar_playlist.setGeometry(QRect(560, 160, 101, 16))
        self.progressBar_playlist.setValue(24)
        self.btn_playlist_download = QPushButton(self.tab_playlist)
        self.btn_playlist_download.setObjectName(u"btn_playlist_download")
        self.btn_playlist_download.setGeometry(QRect(560, 180, 101, 31))
        self.btn_playlist_clear = QPushButton(self.tab_playlist)
        self.btn_playlist_clear.setObjectName(u"btn_playlist_clear")
        self.btn_playlist_clear.setGeometry(QRect(560, 260, 101, 31))
        self.textEdit_playlist_log = QTextEdit(self.tab_playlist)
        self.textEdit_playlist_log.setObjectName(u"textEdit_playlist_log")
        self.textEdit_playlist_log.setGeometry(QRect(370, 70, 181, 221))
        self.btn_playlist_stopdownload = QPushButton(self.tab_playlist)
        self.btn_playlist_stopdownload.setObjectName(u"btn_playlist_stopdownload")
        self.btn_playlist_stopdownload.setGeometry(QRect(560, 220, 101, 31))
        self.tabWidget.addTab(self.tab_playlist, "")
        self.tab_Information = QWidget()
        self.tab_Information.setObjectName(u"tab_Information")
        self.textEdit = QTextEdit(self.tab_Information)
        self.textEdit.setObjectName(u"textEdit")
        self.textEdit.setGeometry(QRect(3, 4, 661, 281))
        self.tabWidget.addTab(self.tab_Information, "")

        self.retranslateUi(Widget)

        self.tabWidget.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(Widget)
    # setupUi

    def retranslateUi(self, Widget):
        Widget.setWindowTitle(QCoreApplication.translate("Widget", u"NEXA Core v1.0", None))
        self.btn_paste.setText(QCoreApplication.translate("Widget", u"Paste", None))
        self.btn_download.setText(QCoreApplication.translate("Widget", u"Download", None))
        self.btn_browse.setText(QCoreApplication.translate("Widget", u"Browse", None))
        self.btn_clear.setText(QCoreApplication.translate("Widget", u"Clear", None))
        self.btn_stopdownload.setText(QCoreApplication.translate("Widget", u"Stop", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.tab_single), QCoreApplication.translate("Widget", u"Single", None))
        self.btn_playlist_paste.setText(QCoreApplication.translate("Widget", u"Paste", None))
        self.btn_playlist_fetch.setText(QCoreApplication.translate("Widget", u"Fetch", None))
        self.btn_playlist_browse.setText(QCoreApplication.translate("Widget", u"Browse", None))
        self.btn_playlist_download.setText(QCoreApplication.translate("Widget", u"Download All", None))
        self.btn_playlist_clear.setText(QCoreApplication.translate("Widget", u"Clear", None))
        self.btn_playlist_stopdownload.setText(QCoreApplication.translate("Widget", u"Stop", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.tab_playlist), QCoreApplication.translate("Widget", u"Playlist", None))
        self.textEdit.setHtml(QCoreApplication.translate("Widget", u"<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><meta charset=\"utf-8\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"hr { height: 1px; border-width: 0; }\n"
"li.unchecked::marker { content: \"\\2610\"; }\n"
"li.checked::marker { content: \"\\2612\"; }\n"
"</style></head><body style=\" font-family:'Segoe UI'; font-size:9pt; font-weight:400; font-style:normal;\">\n"
"<p style=\" margin-top:12px; margin-bottom:12px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-weight:700;\">App name:</span> NEXA.CORE</p>\n"
"<p style=\" margin-top:12px; margin-bottom:12px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-weight:700;\">Version:</span> 1.0.0</p>\n"
"<p style=\" margin-top:12px; margin-bottom:12px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-wei"
                        "ght:700;\">Description:</span> A fast and simple YouTube downloader. Download videos in multiple quality levels or extract audio as MP3 with a single click. Supports single videos and full playlists.</p>\n"
"<p style=\" margin-top:12px; margin-bottom:12px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-weight:700;\">Author:</span> PHAN VU THANH NHAN</p>\n"
"<p style=\" margin-top:12px; margin-bottom:12px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-weight:700;\">Contact:</span> <a href=\"mailto:your@email.com\"><span style=\" text-decoration: underline; color:#1f9b5d;\">macvuthanh@gmail.com</span></a></p></body></html>", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.tab_Information), QCoreApplication.translate("Widget", u"Information", None))
    # retranslateUi

