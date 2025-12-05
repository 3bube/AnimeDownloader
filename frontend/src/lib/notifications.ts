/**
 * Push Notification Utilities for Anime Downloader
 */

const VAPID_PUBLIC_KEY = import.meta.env.VITE_VAPID_PUBLIC_KEY || "";

export interface NotificationPayload {
  title: string;
  body: string;
  icon?: string;
  badge?: string;
  tag?: string;
  url?: string;
  data?: Record<string, unknown>;
}

/**
 * Check if notifications are supported
 */
export function isNotificationSupported(): boolean {
  return "Notification" in window && "serviceWorker" in navigator;
}

/**
 * Check if push is supported
 */
export function isPushSupported(): boolean {
  return "PushManager" in window;
}

/**
 * Get current notification permission status
 */
export function getNotificationPermission(): NotificationPermission {
  if (!isNotificationSupported()) return "denied";
  return Notification.permission;
}

/**
 * Request notification permission
 */
export async function requestNotificationPermission(): Promise<NotificationPermission> {
  if (!isNotificationSupported()) {
    console.warn("Notifications not supported in this browser");
    return "denied";
  }

  try {
    const permission = await Notification.requestPermission();
    return permission;
  } catch (error) {
    console.error("Error requesting notification permission:", error);
    return "denied";
  }
}

/**
 * Show a local notification (doesn't require push subscription)
 */
export async function showLocalNotification(
  title: string,
  options?: NotificationOptions
): Promise<boolean> {
  if (!isNotificationSupported()) {
    console.warn("Notifications not supported");
    return false;
  }

  if (Notification.permission !== "granted") {
    console.warn("Notification permission not granted");
    return false;
  }

  try {
    // Try to use service worker notification if available
    const registration = await navigator.serviceWorker.ready;
    // Service worker notifications support more options than regular Notification API
    await registration.showNotification(title, {
      icon: "/icons/icon-192x192.png",
      badge: "/icons/icon-72x72.png",
      ...options,
    } as NotificationOptions);
    return true;
  } catch (error) {
    // Fallback to regular notification
    try {
      new Notification(title, {
        icon: "/icons/icon-192x192.png",
        ...options,
      });
      return true;
    } catch (e) {
      console.error("Failed to show notification:", e);
      return false;
    }
  }
}

/**
 * Convert URL-safe base64 to Uint8Array for VAPID key
 */
function urlBase64ToUint8Array(base64String: string): Uint8Array {
  const padding = "=".repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/");

  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);

  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
}

/**
 * Subscribe to push notifications
 */
export async function subscribeToPush(): Promise<PushSubscription | null> {
  if (!isPushSupported()) {
    console.warn("Push notifications not supported");
    return null;
  }

  try {
    const registration = await navigator.serviceWorker.ready;

    // Check if already subscribed
    let subscription = await registration.pushManager.getSubscription();

    if (subscription) {
      return subscription;
    }

    // Subscribe with VAPID key if available
    const subscribeOptions: PushSubscriptionOptionsInit = {
      userVisibleOnly: true,
    };

    if (VAPID_PUBLIC_KEY) {
      const keyArray = urlBase64ToUint8Array(VAPID_PUBLIC_KEY);
      subscribeOptions.applicationServerKey = keyArray.buffer as ArrayBuffer;
    }

    subscription = await registration.pushManager.subscribe(subscribeOptions);
    return subscription;
  } catch (error) {
    console.error("Failed to subscribe to push notifications:", error);
    return null;
  }
}

/**
 * Unsubscribe from push notifications
 */
export async function unsubscribeFromPush(): Promise<boolean> {
  try {
    const registration = await navigator.serviceWorker.ready;
    const subscription = await registration.pushManager.getSubscription();

    if (subscription) {
      await subscription.unsubscribe();
      return true;
    }
    return false;
  } catch (error) {
    console.error("Failed to unsubscribe from push:", error);
    return false;
  }
}

/**
 * Get current push subscription
 */
export async function getPushSubscription(): Promise<PushSubscription | null> {
  if (!isPushSupported()) return null;

  try {
    const registration = await navigator.serviceWorker.ready;
    return await registration.pushManager.getSubscription();
  } catch (error) {
    console.error("Error getting push subscription:", error);
    return null;
  }
}

/**
 * Notification Manager class for managing notification state
 */
export class NotificationManager {
  private static instance: NotificationManager;
  private pollInterval: number | null = null;
  private lastCheckTime: Date = new Date();
  private onNotificationCallback:
    | ((notification: NotificationPayload) => void)
    | null = null;

  private constructor() {}

  static getInstance(): NotificationManager {
    if (!NotificationManager.instance) {
      NotificationManager.instance = new NotificationManager();
    }
    return NotificationManager.instance;
  }

  /**
   * Initialize notification manager and request permissions
   */
  async initialize(): Promise<boolean> {
    if (!isNotificationSupported()) {
      console.warn("Notifications not supported");
      return false;
    }

    const permission = await requestNotificationPermission();
    return permission === "granted";
  }

  /**
   * Start polling for notifications from the server
   */
  startPolling(intervalMs: number = 30000): void {
    if (this.pollInterval) {
      this.stopPolling();
    }

    this.pollInterval = window.setInterval(async () => {
      await this.checkForNotifications();
    }, intervalMs);

    // Initial check
    this.checkForNotifications();
  }

  /**
   * Stop polling for notifications
   */
  stopPolling(): void {
    if (this.pollInterval) {
      clearInterval(this.pollInterval);
      this.pollInterval = null;
    }
  }

  /**
   * Set callback for when notifications are received
   */
  onNotification(callback: (notification: NotificationPayload) => void): void {
    this.onNotificationCallback = callback;
  }

  /**
   * Check for new notifications from the server
   */
  private async checkForNotifications(): Promise<void> {
    try {
      const response = await fetch(
        `${import.meta.env.VITE_API_URL || "http://localhost:8000"}/api/notifications?since=${this.lastCheckTime.toISOString()}`
      );

      if (!response.ok) return;

      const notifications: NotificationPayload[] = await response.json();
      this.lastCheckTime = new Date();

      for (const notification of notifications) {
        // Show browser notification
        await showLocalNotification(notification.title, {
          body: notification.body,
          tag: notification.tag,
          data: notification.data,
        });

        // Call callback if set
        if (this.onNotificationCallback) {
          this.onNotificationCallback(notification);
        }
      }
    } catch (error) {
      console.error("Error checking for notifications:", error);
    }
  }

  /**
   * Show a download complete notification
   */
  async showDownloadComplete(
    animeTitle: string,
    episode: number,
    quality: string
  ): Promise<void> {
    await showLocalNotification("Download Complete! 🎉", {
      body: `${animeTitle} - Episode ${episode} (${quality}p) has finished downloading!`,
      tag: `download-${animeTitle}-${episode}`,
      icon: "/icons/icon-192x192.png",
      badge: "/icons/icon-72x72.png",
      vibrate: [200, 100, 200],
      requireInteraction: true,
      actions: [
        { action: "open", title: "Open App" },
        { action: "dismiss", title: "Dismiss" },
      ],
    } as NotificationOptions);
  }

  /**
   * Show a download failed notification
   */
  async showDownloadFailed(
    animeTitle: string,
    episode: number,
    reason?: string
  ): Promise<void> {
    await showLocalNotification("Download Failed ❌", {
      body: `${animeTitle} - Episode ${episode} failed to download.${reason ? ` Reason: ${reason}` : ""}`,
      tag: `download-failed-${animeTitle}-${episode}`,
      icon: "/icons/icon-192x192.png",
    });
  }

  /**
   * Show a scheduled download starting notification
   */
  async showDownloadStarting(
    animeTitle: string,
    episode: number
  ): Promise<void> {
    await showLocalNotification("Download Starting 📥", {
      body: `${animeTitle} - Episode ${episode} is now downloading...`,
      tag: `download-starting-${animeTitle}-${episode}`,
      icon: "/icons/icon-192x192.png",
    });
  }
}

// Export singleton instance
export const notificationManager = NotificationManager.getInstance();
