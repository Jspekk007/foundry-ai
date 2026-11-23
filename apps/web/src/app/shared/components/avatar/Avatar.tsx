import Image from "next/image";
import styles from "@/app/shared/components/avatar/Avatar.module.scss";

export const Avatar = () => {
  const avatarUrl = "https://avatars.githubusercontent.com/u/12345678?v=4"; // Replace with your avatar URL

  return (
    <div className={styles.avatar}>
      <Image
        className={styles["avatar-image"]}
        src={avatarUrl}
        alt="User Avatar"
        width={40}
        height={40}
        draggable="false"
      />
    </div>
  );
};
