package org.deskbuddy.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.os.Build;
import android.os.IBinder;

/** A quiet notification that tells Android to leave the app running. */
public class KeepAlive extends Service {
    @Override public int onStartCommand(Intent intent, int flags, int id) {
        Link.start(this);
        Notification.Builder b;
        if (Build.VERSION.SDK_INT >= 26) {
            getSystemService(NotificationManager.class).createNotificationChannel(new NotificationChannel("run", "Running", NotificationManager.IMPORTANCE_MIN));
            b = new Notification.Builder(this, "run");
        } else b = new Notification.Builder(this);
        startForeground(1, b.setSmallIcon(R.drawable.icon).setContentTitle("deskbuddy is running").setOngoing(true)
            .setContentIntent(PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class), 0)).build());
        return START_STICKY;
    }
    @Override public IBinder onBind(Intent i) { return null; }
}
