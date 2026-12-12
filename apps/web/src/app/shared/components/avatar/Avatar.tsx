import Image from "next/image";
import styles from "@/app/shared/components/avatar/Avatar.module.scss";
import { AvatarProps } from "./Avatar.types";
import { MessageRole } from "@/app/features/chat/types/chat";
import { Icon } from "../icon/Icon";

export const Avatar = ({ role }: AvatarProps) => {
  const avatarUrl = "https://avatars.githubusercontent.com/u/12345678?v=4";

  return (
    <div className={styles.avatar}>
      {role === MessageRole.ASSISTANT ? (
        <Icon icon="aiBot" className={styles["avatar-icon"]} />
      ) : (
        <Image
          className={styles["avatar-image"]}
          src={avatarUrl}
          alt="User Avatar"
          width={40}
          height={40}
          draggable="false"
        />
      )}
    </div>
  );
};
